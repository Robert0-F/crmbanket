"""Staff days-worked report — unique calendar dates with EventStaffPayment."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, time

from django.utils import timezone

from crm.models import Employee, Event, EventStaffPayment


def _aware_range(date_from: date, date_to: date):
    tz = timezone.get_current_timezone()
    start = timezone.make_aware(datetime.combine(date_from, time.min), tz)
    end = timezone.make_aware(datetime.combine(date_to, time.max), tz)
    return start, end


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
    start, end = _aware_range(date_from, date_to)
    tz = timezone.get_current_timezone()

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

    by_emp: dict[int, dict] = {}
    dates_by_emp: dict[int, set[str]] = defaultdict(set)

    for pay in payments:
        emp = pay.employee
        local_day = timezone.localtime(pay.event.starts_at, tz).date().isoformat()
        dates_by_emp[emp.pk].add(local_day)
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
            }
        )

    rows.sort(key=lambda r: (-r["days_count"], r["name"].lower()))
    return rows
