"""Soft conflict + day-density warnings for event create/update."""

from __future__ import annotations

from datetime import datetime, time, timedelta
from decimal import Decimal

from django.db.models import Sum
from django.utils import timezone

from crm.models import Event, HallSettings
from crm.services.overlap import find_soft_overlaps


def _day_bounds(local_date):
    tz = timezone.get_current_timezone()
    start = timezone.make_aware(datetime.combine(local_date, time.min), tz)
    end = start + timedelta(days=1)
    return start, end


def collect_event_warnings(
    *,
    starts_at,
    ends_at,
    guests: int | None,
    status: str,
    exclude_pk=None,
) -> list[dict]:
    """
    Return list of {code, message_ru}. Soft only — caller still hard-blocks booked∩booked.
    """
    warnings: list[dict] = []
    settings = HallSettings.get_solo()

    overlaps = find_soft_overlaps(starts_at, ends_at, exclude_pk=exclude_pk)
    # If we're saving as booked, hard path already rejected other booked;
    # remaining overlaps are hold↔booked / hold↔hold / booked↔hold.
    for other in overlaps:
        if status == Event.Status.BOOKED and other.status == Event.Status.BOOKED:
            continue  # hard 409 path
        if status == Event.Status.BOOKED and other.status == Event.Status.HOLD:
            warnings.append(
                {
                    "code": "overlap_hold",
                    "message_ru": (
                        f"Пересечение с холдом #{other.pk}"
                        f" ({other.title or other.client.full_name})."
                    ),
                }
            )
        elif status == Event.Status.HOLD and other.status == Event.Status.BOOKED:
            warnings.append(
                {
                    "code": "overlap_booked",
                    "message_ru": (
                        f"Пересечение с бронью #{other.pk}"
                        f" ({other.title or other.client.full_name})."
                    ),
                }
            )
        elif status == Event.Status.HOLD and other.status == Event.Status.HOLD:
            warnings.append(
                {
                    "code": "overlap_hold",
                    "message_ru": (
                        f"Пересечение с другим холдом #{other.pk}"
                        f" ({other.title or other.client.full_name})."
                    ),
                }
            )
        elif status not in (Event.Status.BOOKED, Event.Status.HOLD):
            # draft overlapping busy day — still soft-warn
            if other.status in (Event.Status.BOOKED, Event.Status.HOLD):
                warnings.append(
                    {
                        "code": "overlap_busy",
                        "message_ru": (
                            f"На это время уже есть {other.get_status_display().lower()}"
                            f" #{other.pk}."
                        ),
                    }
                )

    tz = timezone.get_current_timezone()
    local_date = timezone.localtime(starts_at, tz).date()
    day_start, day_end = _day_bounds(local_date)
    day_qs = Event.objects.filter(
        starts_at__gte=day_start,
        starts_at__lt=day_end,
    ).exclude(status=Event.Status.CANCELLED)
    if exclude_pk:
        day_qs = day_qs.exclude(pk=exclude_pk)

    # Include the event being saved in density counts
    other_count = day_qs.count()
    events_count = other_count + (
        0 if status == Event.Status.CANCELLED else 1
    )
    guests_sum = day_qs.aggregate(s=Sum("guests"))["s"] or 0
    guests_sum = int(guests_sum)
    if status != Event.Status.CANCELLED and guests:
        guests_sum += int(guests)

    if events_count > settings.max_events_per_day:
        warnings.append(
            {
                "code": "density_events",
                "message_ru": (
                    f"Плотность дня: {events_count} событий "
                    f"(порог {settings.max_events_per_day})."
                ),
            }
        )
    if guests_sum > settings.max_guests_per_day:
        warnings.append(
            {
                "code": "density_guests",
                "message_ru": (
                    f"Плотность дня: {guests_sum} гостей "
                    f"(порог {settings.max_guests_per_day})."
                ),
            }
        )

    # Dedupe by code+message
    seen = set()
    unique = []
    for w in warnings:
        key = (w["code"], w["message_ru"])
        if key not in seen:
            seen.add(key)
            unique.append(w)
    return unique
