"""Staff days-worked report — unique calendar dates with EventStaffPayment."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, time
from decimal import Decimal

from django.utils import timezone

from crm.models import Employee, Event, EventStaffPayment


def _aware_range(date_from: date, date_to: date):
    tz = timezone.get_current_timezone()
    start = timezone.make_aware(datetime.combine(date_from, time.min), tz)
    end = timezone.make_aware(datetime.combine(date_to, time.max), tz)
    return start, end


def _payments_qs(*, date_from: date, date_to: date, role: str | None = None, is_active: bool | None = None):
    start, end = _aware_range(date_from, date_to)
    payments = (
        EventStaffPayment.objects.select_related("employee", "event")
        .filter(
            event__starts_at__gte=start,
            event__starts_at__lte=end,
        )
        .exclude(event__status=Event.Status.CANCELLED)
    )
    if role:
        payments = payments.filter(employee__role=role)
    if is_active is not None:
        payments = payments.filter(employee__is_active=is_active)
    return payments


def staff_days_worked(
    *,
    date_from: date,
    date_to: date,
    role: str | None = None,
    is_active: bool | None = None,
) -> list[dict]:
    """
    Day worked = unique Europe/Moscow calendar dates where employee has ≥1
    EventStaffPayment on a non-cancelled event whose local starts_at date ∈ [from, to].
    """
    tz = timezone.get_current_timezone()
    payments = _payments_qs(
        date_from=date_from, date_to=date_to, role=role, is_active=is_active
    )

    by_emp: dict[int, dict] = {}
    dates_by_emp: dict[int, set[str]] = defaultdict(set)
    earnings_by_emp: dict[int, Decimal] = defaultdict(lambda: Decimal("0"))

    for pay in payments:
        emp = pay.employee
        local_day = timezone.localtime(pay.event.starts_at, tz).date().isoformat()
        dates_by_emp[emp.pk].add(local_day)
        earnings_by_emp[emp.pk] += pay.amount
        if emp.pk not in by_emp:
            by_emp[emp.pk] = {
                "employee_id": emp.pk,
                "name": emp.name,
                "role": emp.role,
                "role_display": emp.get_role_display(),
                "is_active": emp.is_active,
            }

    rows = []
    for emp_id, meta in by_emp.items():
        dates = sorted(dates_by_emp[emp_id])
        rows.append(
            {
                **meta,
                "days_count": len(dates),
                "dates": dates,
                "earnings_total": earnings_by_emp[emp_id],
            }
        )

    rows.sort(key=lambda r: (-r["days_count"], r["name"].lower()))
    return rows


def staff_days_overview(
    *,
    date_from: date,
    date_to: date,
    role: str | None = None,
    is_active: bool | None = None,
) -> list[dict]:
    """
    Calendar overview: per local day — staff count, who worked, how much.
    Amounts per employee are summed if multiple payments that day.
    """
    tz = timezone.get_current_timezone()
    payments = _payments_qs(
        date_from=date_from, date_to=date_to, role=role, is_active=is_active
    )

    # date -> employee_id -> row
    by_day: dict[str, dict[int, dict]] = defaultdict(dict)
    day_totals: dict[str, Decimal] = defaultdict(lambda: Decimal("0"))

    for pay in payments:
        emp = pay.employee
        local_day = timezone.localtime(pay.event.starts_at, tz).date().isoformat()
        day_totals[local_day] += pay.amount
        slot = by_day[local_day].get(emp.pk)
        if slot is None:
            by_day[local_day][emp.pk] = {
                "employee_id": emp.pk,
                "name": emp.name,
                "role": emp.role,
                "role_display": emp.get_role_display(),
                "amount": pay.amount,
            }
        else:
            slot["amount"] += pay.amount

    rows = []
    for day in sorted(by_day.keys()):
        staff = sorted(by_day[day].values(), key=lambda s: s["name"].lower())
        rows.append(
            {
                "date": day,
                "staff_count": len(staff),
                "earnings_total": day_totals[day],
                "staff": staff,
            }
        )
    return rows


def staff_days_employee(
    *,
    employee_id: int,
    date_from: date,
    date_to: date,
) -> dict | None:
    """Employee detail: work dots (dates) + earnings for period."""
    try:
        emp = Employee.objects.get(pk=employee_id)
    except Employee.DoesNotExist:
        return None

    tz = timezone.get_current_timezone()
    payments = _payments_qs(date_from=date_from, date_to=date_to).filter(
        employee_id=employee_id
    )

    # date -> aggregate
    by_date: dict[str, dict] = {}
    earnings_total = Decimal("0")

    for pay in payments:
        local_day = timezone.localtime(pay.event.starts_at, tz).date().isoformat()
        earnings_total += pay.amount
        slot = by_date.get(local_day)
        if slot is None:
            by_date[local_day] = {
                "date": local_day,
                "amount": pay.amount,
                "events": [
                    {
                        "event_id": pay.event_id,
                        "title": pay.event.title or "",
                        "amount": pay.amount,
                    }
                ],
            }
        else:
            slot["amount"] += pay.amount
            slot["events"].append(
                {
                    "event_id": pay.event_id,
                    "title": pay.event.title or "",
                    "amount": pay.amount,
                }
            )

    dates = [by_date[d] for d in sorted(by_date.keys())]
    return {
        "employee_id": emp.pk,
        "name": emp.name,
        "role": emp.role,
        "role_display": emp.get_role_display(),
        "is_active": emp.is_active,
        "days_count": len(dates),
        "earnings_total": earnings_total,
        "dates": dates,
    }
