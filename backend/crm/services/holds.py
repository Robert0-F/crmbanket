"""Hold TTL helpers and expire job."""

from __future__ import annotations

from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from crm.models import Event, EventLog, HallSettings


def default_hold_expires_at(from_dt=None):
    settings = HallSettings.get_solo()
    base = from_dt or timezone.now()
    return base + timedelta(hours=settings.default_hold_hours)


def apply_hold_defaults(event: Event) -> None:
    """When status becomes hold, ensure hold_expires_at is set."""
    if event.status != Event.Status.HOLD:
        return
    if event.hold_expires_at is None:
        event.hold_expires_at = default_hold_expires_at()


def expire_holds(*, now=None) -> list[Event]:
    """
    Proсроченный hold без депозита → draft|cancelled (HallSettings.hold_expire_to)
    + EventLog note. Holds with deposit paid are skipped.
    """
    now = now or timezone.now()
    settings = HallSettings.get_solo()
    target = settings.hold_expire_to
    reason = f"Авто-снятие холда (истёк срок → {target})"

    qs = Event.objects.filter(
        status=Event.Status.HOLD,
        hold_expires_at__isnull=False,
        hold_expires_at__lte=now,
    )
    expired: list[Event] = []
    for event in qs:
        if event.has_deposit_paid():
            continue
        with transaction.atomic():
            event.status = target
            event.hold_released_reason = reason
            event.save(
                update_fields=[
                    "status",
                    "hold_released_reason",
                    "updated_at",
                ]
            )
            EventLog.objects.create(
                event=event,
                at=now,
                actor=None,
                message=reason,
            )
            expired.append(event)
    return expired
