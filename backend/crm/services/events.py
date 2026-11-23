from decimal import Decimal

from django.db import transaction

from crm.models import Event, HallSettings
from crm.services.holds import apply_hold_defaults
from crm.services.overlap import OverlapError, assert_no_booked_overlap
from crm.services.warnings import collect_event_warnings


class EventValidationError(Exception):
    def __init__(self, detail: str, code: str | None = None, errors: dict | None = None):
        self.detail = detail
        self.code = code
        self.errors = errors
        super().__init__(detail)


def validate_revenue_for_booked(event: Event) -> None:
    if event.status != Event.Status.BOOKED:
        return
    if event.revenue_mode == Event.RevenueMode.BANQUET_TOTAL:
        if event.banquet_total is None:
            raise EventValidationError(
                "Для статуса booked укажите сумму банкета.",
                code="revenue_required",
                errors={"banquet_total": ["Обязательно при revenue_mode=banquet_total."]},
            )
    else:
        if event.avg_check is None or event.guests is None:
            raise EventValidationError(
                "Для статуса booked укажите средний чек и число гостей.",
                code="revenue_required",
                errors={
                    "avg_check": ["Обязательно при revenue_mode=avg_check."],
                    "guests": ["Обязательно при revenue_mode=avg_check."],
                },
            )


def save_event(
    event: Event,
    *,
    category_codes: list[str] | None = None,
    collect_warnings: bool = True,
) -> tuple[Event, list[dict]]:
    if event.ends_at <= event.starts_at:
        raise EventValidationError(
            "Время окончания должно быть позже начала.",
            errors={"ends_at": ["Должно быть позже starts_at."]},
        )
    validate_revenue_for_booked(event)
    apply_hold_defaults(event)

    if event.status == Event.Status.BOOKED:
        assert_no_booked_overlap(event.starts_at, event.ends_at, exclude_pk=event.pk)

    warnings: list[dict] = []
    if collect_warnings and event.status != Event.Status.CANCELLED:
        warnings = collect_event_warnings(
            starts_at=event.starts_at,
            ends_at=event.ends_at,
            guests=event.guests,
            status=event.status,
            exclude_pk=event.pk,
        )

    with transaction.atomic():
        event.sync_fully_paid()
        event.save()
        if category_codes is not None:
            from crm.models import Category

            cats = list(Category.objects.filter(code__in=category_codes))
            event.categories.set(cats)
    return event, warnings


def cancel_event(event: Event) -> Event:
    event.status = Event.Status.CANCELLED
    event.save(update_fields=["status", "updated_at"])
    return event


def confirm_event(event: Event) -> Event:
    event.status = Event.Status.BOOKED
    event, _ = save_event(event, collect_warnings=False)
    return event


def event_revenue(event: Event) -> Decimal:
    return event.revenue


def effective_hall_settings() -> HallSettings:
    return HallSettings.get_solo()
