from datetime import datetime, time, timedelta
from decimal import Decimal

from django.db.models import Prefetch, Q, Sum
from django.utils import timezone
from django.utils.dateparse import parse_date, parse_datetime
from rest_framework import status, viewsets
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from crm.models import (
    Category,
    Client,
    Employee,
    Event,
    EventStaffPayment,
    ExpenseLine,
    MonthlyHallRent,
    StaffRole,
)
from crm.services.events import EventValidationError, cancel_event, confirm_event
from crm.services.overlap import OverlapError

from .serializers import (
    CalendarEventBriefSerializer,
    CategorySerializer,
    ClientSerializer,
    EmployeeSerializer,
    EventDetailSerializer,
    EventListSerializer,
    EventSerializer,
    EventStaffPaymentSerializer,
    ExpenseLineSerializer,
    MonthlyHallRentSerializer,
    StaffRoleSerializer,
)


def _parse_dt(raw, *, end_of_day=False):
    if not raw:
        return None
    # Prefer date-only path so end_of_day works for YYYY-MM-DD query params
    # (some Django versions may also accept date-only in parse_datetime as midnight).
    d = parse_date(raw) if len(str(raw).strip()) <= 10 else None
    if d is not None and "T" not in str(raw) and " " not in str(raw).strip():
        dt = datetime.combine(d, time.max if end_of_day else time.min)
    else:
        dt = parse_datetime(raw)
        if dt is None:
            d = parse_date(raw)
            if d is None:
                return None
            dt = datetime.combine(d, time.max if end_of_day else time.min)
    if timezone.is_naive(dt):
        dt = timezone.make_aware(dt, timezone.get_current_timezone())
    return dt


def _months_overlapping(start, end):
    """Yield (year, month) pairs overlapping [start, end] inclusive by local dates."""
    tz = timezone.get_current_timezone()
    cur = start.astimezone(tz).date().replace(day=1)
    end_date = end.astimezone(tz).date()
    while cur <= end_date:
        yield cur.year, cur.month
        if cur.month == 12:
            cur = cur.replace(year=cur.year + 1, month=1)
        else:
            cur = cur.replace(month=cur.month + 1)


def _hall_rent_total(start, end) -> Decimal:
    pairs = list(_months_overlapping(start, end))
    if not pairs:
        return Decimal("0")
    q = Q()
    for year, month in pairs:
        q |= Q(year=year, month=month)
    total = MonthlyHallRent.objects.filter(q).aggregate(s=Sum("amount"))["s"]
    return total if total is not None else Decimal("0")


def _sum_event_money(events):
    events = list(events)
    revenue = sum((e.revenue for e in events), Decimal("0"))
    event_ids = [e.pk for e in events]
    expenses = (
        ExpenseLine.objects.filter(event_id__in=event_ids).aggregate(s=Sum("amount"))["s"]
        or Decimal("0")
    )
    staff = (
        EventStaffPayment.objects.filter(event_id__in=event_ids).aggregate(s=Sum("amount"))[
            "s"
        ]
        or Decimal("0")
    )
    by_kind_rows = (
        ExpenseLine.objects.filter(event_id__in=event_ids)
        .values("kind")
        .annotate(total=Sum("amount"))
    )
    expenses_by_kind = {row["kind"]: row["total"] for row in by_kind_rows}
    return revenue, expenses, staff, expenses_by_kind


@api_view(["GET"])
@permission_classes([AllowAny])
def health(request):
    return Response({"ok": True})


class ClientViewSet(viewsets.ModelViewSet):
    queryset = Client.objects.all()
    serializer_class = ClientSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.query_params.get("q")
        ordering = self.request.query_params.get("ordering")
        if q:
            qs = qs.filter(Q(full_name__icontains=q) | Q(phone__icontains=q))
        if ordering:
            allowed = {"full_name", "-full_name", "created_at", "-created_at", "phone", "-phone"}
            if ordering in allowed:
                qs = qs.order_by(ordering)
        return qs

    def destroy(self, request, *args, **kwargs):
        client = self.get_object()
        if client.events.filter(status=Event.Status.BOOKED).exists():
            return Response(
                {
                    "detail": "Нельзя удалить клиента с активными бронями.",
                    "code": "has_booked_events",
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        client.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.all()
    serializer_class = EmployeeSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        qs = super().get_queryset()
        role = self.request.query_params.get("role")
        if role:
            qs = qs.filter(role=role)
        active = self.request.query_params.get("is_active")
        if active is not None and active != "":
            qs = qs.filter(
                is_active=str(active).lower() in ("1", "true", "yes")
            )
        q = self.request.query_params.get("q")
        if q:
            qs = qs.filter(Q(name__icontains=q) | Q(phone__icontains=q))
        return qs


class MonthlyHallRentViewSet(viewsets.ModelViewSet):
    queryset = MonthlyHallRent.objects.all()
    serializer_class = MonthlyHallRentSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]
    pagination_class = None

    def get_queryset(self):
        qs = super().get_queryset()
        year = self.request.query_params.get("year")
        month = self.request.query_params.get("month")
        if year:
            qs = qs.filter(year=year)
        if month:
            qs = qs.filter(month=month)
        return qs


class EventViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "post", "patch", "delete", "head", "options"]

    def get_queryset(self):
        qs = Event.objects.select_related("client").prefetch_related(
            "categories",
            Prefetch(
                "expense_lines",
                queryset=ExpenseLine.objects.select_related("staff_role"),
            ),
            Prefetch(
                "staff_payments",
                queryset=EventStaffPayment.objects.select_related("employee"),
            ),
        )
        params = self.request.query_params
        if status_f := params.get("status"):
            qs = qs.filter(status=status_f)
        if client := params.get("client"):
            qs = qs.filter(client_id=client)
        if q := params.get("q"):
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(client__full_name__icontains=q)
                | Q(client__phone__icontains=q)
                | Q(notes__icontains=q)
            )
        start = _parse_dt(params.get("from"))
        end = _parse_dt(params.get("to"), end_of_day=True)
        if start:
            qs = qs.filter(starts_at__gte=start)
        if end:
            qs = qs.filter(starts_at__lte=end)
        return qs

    def get_serializer_class(self):
        if self.action == "retrieve":
            return EventDetailSerializer
        if self.action == "list":
            return EventListSerializer
        return EventSerializer

    def destroy(self, request, *args, **kwargs):
        event = self.get_object()
        if event.status == Event.Status.DRAFT:
            event.delete()
            return Response(status=status.HTTP_204_NO_CONTENT)
        cancel_event(event)
        return Response(EventDetailSerializer(event, context={"include_expenses": True}).data)

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        event = cancel_event(self.get_object())
        return Response(EventDetailSerializer(event, context={"include_expenses": True}).data)

    @action(detail=True, methods=["post"])
    def confirm(self, request, pk=None):
        event = self.get_object()
        try:
            event = confirm_event(event)
        except OverlapError as exc:
            return Response(
                {"detail": str(exc), "code": "overlap"},
                status=status.HTTP_409_CONFLICT,
            )
        except EventValidationError as exc:
            body = {"detail": exc.detail}
            if exc.code:
                body["code"] = exc.code
            if exc.errors:
                body["errors"] = exc.errors
            return Response(body, status=status.HTTP_400_BAD_REQUEST)
        return Response(EventDetailSerializer(event, context={"include_expenses": True}).data)

    @action(detail=True, methods=["get", "post"], url_path="expenses")
    def expenses(self, request, pk=None):
        event = self.get_object()
        if request.method == "GET":
            lines = event.expense_lines.select_related("staff_role")
            return Response(ExpenseLineSerializer(lines, many=True).data)

        data = {**request.data, "event": event.pk}
        serializer = ExpenseLineSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        line = serializer.save(event=event)
        return Response(ExpenseLineSerializer(line).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get", "post"], url_path="staff-payments")
    def staff_payments(self, request, pk=None):
        event = self.get_object()
        if request.method == "GET":
            rows = event.staff_payments.select_related("employee")
            return Response(EventStaffPaymentSerializer(rows, many=True).data)

        data = {**request.data, "event": event.pk}
        serializer = EventStaffPaymentSerializer(data=data)
        serializer.is_valid(raise_exception=True)
        row = serializer.save(event=event)
        return Response(
            EventStaffPaymentSerializer(row).data, status=status.HTTP_201_CREATED
        )


class ExpenseLineViewSet(viewsets.ModelViewSet):
    queryset = ExpenseLine.objects.select_related("staff_role", "event")
    serializer_class = ExpenseLineSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "delete", "head", "options"]


class EventStaffPaymentViewSet(viewsets.ModelViewSet):
    queryset = EventStaffPayment.objects.select_related("employee", "event")
    serializer_class = EventStaffPaymentSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "delete", "head", "options"]


class StaffRoleViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = StaffRole.objects.filter(is_active=True)
    serializer_class = StaffRoleSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None


class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        qs = super().get_queryset()
        kind = self.request.query_params.get("kind")
        if kind:
            qs = qs.filter(kind=kind)
        return qs


class CalendarView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        raw_from = request.query_params.get("from")
        raw_to = request.query_params.get("to")
        if not raw_from or not raw_to:
            return Response(
                {"detail": "Укажите параметры from и to."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        start = _parse_dt(raw_from)
        end = _parse_dt(raw_to, end_of_day=True)
        if start is None or end is None:
            return Response(
                {"detail": "Некорректный формат from/to."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        events = list(
            Event.objects.select_related("client")
            .filter(starts_at__lt=end, ends_at__gt=start)
            .order_by("starts_at")
        )

        days = []
        cur = start.astimezone(timezone.get_current_timezone()).date()
        end_date = end.astimezone(timezone.get_current_timezone()).date()
        while cur <= end_date:
            day_start = timezone.make_aware(
                datetime.combine(cur, time.min), timezone.get_current_timezone()
            )
            day_end = day_start + timedelta(days=1)
            day_events = [
                e for e in events if e.starts_at < day_end and e.ends_at > day_start
            ]
            busy = any(e.status == Event.Status.BOOKED for e in day_events)
            days.append(
                {
                    "date": cur.isoformat(),
                    "busy": busy,
                    "events": CalendarEventBriefSerializer(day_events, many=True).data,
                }
            )
            cur += timedelta(days=1)

        return Response({"days": days})


class StatsSummaryView(APIView):
    """
    Stats for period by event.starts_at.

    Top-level totals: booked events + overlapping monthly hall rent.
    `forecast`: theory profit from bookings (same booked set; +drafts if include_drafts).
    `realized` / `upcoming`: split relative to now (past vs future starts_at).
    """

    permission_classes = [IsAuthenticated]

    def get(self, request):
        raw_from = request.query_params.get("from")
        raw_to = request.query_params.get("to")
        now = timezone.localtime()
        if raw_from:
            start = _parse_dt(raw_from)
        else:
            start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if raw_to:
            end = _parse_dt(raw_to, end_of_day=True)
        else:
            if start.month == 12:
                end = start.replace(year=start.year + 1, month=1)
            else:
                end = start.replace(month=start.month + 1)
            end = end - timedelta(microseconds=1)

        if start is None or end is None:
            return Response(
                {"detail": "Некорректный формат from/to."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        include_drafts = request.query_params.get("include_drafts", "").lower() in (
            "1",
            "true",
            "yes",
        )
        base = Event.objects.filter(starts_at__gte=start, starts_at__lte=end)
        booked = list(
            base.filter(status=Event.Status.BOOKED).prefetch_related(
                "expense_lines", "staff_payments"
            )
        )
        forecast_events = list(booked)
        if include_drafts:
            forecast_events = list(
                base.filter(
                    status__in=[Event.Status.BOOKED, Event.Status.DRAFT]
                ).prefetch_related("expense_lines", "staff_payments")
            )

        revenue_total, expenses_total, staff_total, expenses_by_kind = _sum_event_money(
            booked
        )
        hall_rent_total = _hall_rent_total(start, end)
        profit_total = revenue_total - expenses_total - staff_total - hall_rent_total

        f_rev, f_exp, f_staff, _ = _sum_event_money(forecast_events)
        f_hall = hall_rent_total
        theory_net = f_rev - f_exp - f_staff - f_hall

        now_aware = timezone.now()
        past_booked = [e for e in booked if e.starts_at <= now_aware]
        future_booked = [e for e in booked if e.starts_at > now_aware]
        r_rev, r_exp, r_staff, _ = _sum_event_money(past_booked)
        # Hall rent for realized: months that already started overlapping period∩(-∞, now]
        realized_end = min(end, now_aware)
        realized_hall = (
            _hall_rent_total(start, realized_end) if start <= realized_end else Decimal("0")
        )
        u_rev, u_exp, u_staff, _ = _sum_event_money(future_booked)
        upcoming_start = max(start, now_aware)
        upcoming_hall = (
            _hall_rent_total(upcoming_start, end) if upcoming_start <= end else Decimal("0")
        )
        # Avoid double-counting same month in both splits: upcoming_hall = total - realized
        # months already counted in realized stay there; for overlapping current month,
        # assign full month to realized if month has begun. Simple approach above may
        # double-count current month. Prefer: upcoming_hall = hall_rent_total - realized_hall
        # only when periods don't share months incorrectly.
        # Use exclusive month assignment instead:
        past_months = set(_months_overlapping(start, realized_end)) if start <= realized_end else set()
        all_months = set(_months_overlapping(start, end))
        future_months = all_months - past_months
        if future_months:
            q = Q()
            for year, month in future_months:
                q |= Q(year=year, month=month)
            upcoming_hall = (
                MonthlyHallRent.objects.filter(q).aggregate(s=Sum("amount"))["s"]
                or Decimal("0")
            )
        else:
            upcoming_hall = Decimal("0")
        if past_months:
            q = Q()
            for year, month in past_months:
                q |= Q(year=year, month=month)
            realized_hall = (
                MonthlyHallRent.objects.filter(q).aggregate(s=Sum("amount"))["s"]
                or Decimal("0")
            )
        else:
            realized_hall = Decimal("0")

        return Response(
            {
                "period": {
                    "from": start.date().isoformat(),
                    "to": end.date().isoformat(),
                },
                "events_booked": base.filter(status=Event.Status.BOOKED).count(),
                "events_draft": base.filter(status=Event.Status.DRAFT).count(),
                "events_cancelled": base.filter(status=Event.Status.CANCELLED).count(),
                # Booked events in period + hall rent for overlapping months
                "revenue_total": revenue_total,
                "expenses_total": expenses_total,
                "staff_payments_total": staff_total,
                "hall_rent_total": hall_rent_total,
                "profit_total": profit_total,
                "expenses_by_kind": expenses_by_kind,
                "forecast": {
                    "description": (
                        "Теоретическая прибыль по броням в периоде "
                        "(сумма существующих бронирований, не ML)."
                    ),
                    "statuses_included": (
                        ["booked", "draft"] if include_drafts else ["booked"]
                    ),
                    "events_count": len(forecast_events),
                    "expected_revenue": f_rev,
                    "event_expenses": f_exp,
                    "staff_payments": f_staff,
                    "hall_rent": f_hall,
                    "theory_net_profit": theory_net,
                },
                "realized": {
                    "description": "События со starts_at <= сейчас + аренда за прошедшие месяцы периода.",
                    "events_booked": len(past_booked),
                    "revenue_total": r_rev,
                    "expenses_total": r_exp,
                    "staff_payments_total": r_staff,
                    "hall_rent_total": realized_hall,
                    "profit_total": r_rev - r_exp - r_staff - realized_hall,
                },
                "upcoming": {
                    "description": "Будущие booked в периоде + аренда за ещё не начавшиеся месяцы.",
                    "events_booked": len(future_booked),
                    "expected_revenue": u_rev,
                    "event_expenses": u_exp,
                    "staff_payments": u_staff,
                    "hall_rent": upcoming_hall,
                    "theory_net_profit": u_rev - u_exp - u_staff - upcoming_hall,
                },
                **({"include_drafts": True} if include_drafts else {}),
            }
        )
