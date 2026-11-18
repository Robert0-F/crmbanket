from django.utils import timezone

from crm.models import Event
from crm.services.clients import upsert_client
from crm.services.events import EventValidationError, save_event
from crm.services.overlap import OverlapError
from telegram_bot.parser import (
    EXAMPLE,
    BookingDraft,
    draft_to_datetimes,
    parse_message,
    validate_create_draft,
)


def format_success(event: Event) -> str:
    local_start = timezone.localtime(event.starts_at)
    local_end = timezone.localtime(event.ends_at)
    return (
        f"✅ Бронь #{event.pk} создана\n"
        f"Клиент: {event.client.full_name}\n"
        f"Дата: {local_start:%d.%m.%Y %H:%M}–{local_end:%H:%M}\n"
        f"Статус: {event.status}\n"
        f"Гостей: {event.guests if event.guests is not None else '—'}"
    )


def format_update_success(event: Event) -> str:
    local_start = timezone.localtime(event.starts_at)
    local_end = timezone.localtime(event.ends_at)
    return (
        f"✅ Бронь #{event.pk} обновлена\n"
        f"Клиент: {event.client.full_name}\n"
        f"Дата: {local_start:%d.%m.%Y %H:%M}–{local_end:%H:%M}\n"
        f"Статус: {event.status}\n"
        f"Гостей: {event.guests if event.guests is not None else '—'}"
    )


def process_text(text: str, *, chat_id: str | None = None, message_id: str | None = None) -> str:
    draft = parse_message(text)

    if draft.update_id:
        return _process_update(draft, chat_id=chat_id)

    errors = validate_create_draft(draft)
    if errors:
        return "Не понял сообщение. " + " ".join(errors) + f"\n\n{EXAMPLE}"

    starts, ends = draft_to_datetimes(draft)
    assert starts and ends

    has_money = draft.banquet_total is not None or (
        draft.avg_check is not None and draft.guests is not None
    )
    status = draft.status or ("booked" if has_money else "draft")
    # Architecture: default booked if datetime + client identity parse successfully
    if draft.full_name and starts and draft.status is None:
        status = "booked"

    client = upsert_client(full_name=draft.full_name, phone=draft.phone)
    event = Event(
        client=client,
        title=draft.title,
        starts_at=starts,
        ends_at=ends,
        status=status,
        guests=draft.guests,
        avg_check=draft.avg_check,
        banquet_total=draft.banquet_total,
        revenue_mode=draft.revenue_mode,
        source=Event.Source.TELEGRAM,
        telegram_chat_id=chat_id,
        telegram_message_id=message_id,
        notes=draft.notes or "",
    )

    # If booked but money incomplete → draft with hint
    if status == Event.Status.BOOKED:
        if event.revenue_mode == Event.RevenueMode.BANQUET_TOTAL and event.banquet_total is None:
            event.status = Event.Status.DRAFT
        elif event.revenue_mode == Event.RevenueMode.AVG_CHECK and (
            event.avg_check is None or event.guests is None
        ):
            event.status = Event.Status.DRAFT

    try:
        save_event(event)
    except OverlapError as exc:
        return str(exc)
    except EventValidationError as exc:
        return exc.detail

    reply = format_success(event)
    if event.status == Event.Status.DRAFT:
        reply += "\n⚠️ Сохранено как draft — не хватает данных для подтверждения."
    return reply


def _process_update(draft: BookingDraft, *, chat_id: str | None = None) -> str:
    try:
        event = Event.objects.select_related("client").get(pk=draft.update_id)
    except Event.DoesNotExist:
        return f"Бронь #{draft.update_id} не найдена."

    if draft.guests is not None:
        event.guests = draft.guests
    if draft.avg_check is not None:
        event.avg_check = draft.avg_check
        if draft.banquet_total is None:
            event.revenue_mode = Event.RevenueMode.AVG_CHECK
    if draft.banquet_total is not None:
        event.banquet_total = draft.banquet_total
        event.revenue_mode = Event.RevenueMode.BANQUET_TOTAL
    if draft.title is not None:
        event.title = draft.title
    if draft.notes is not None:
        event.notes = draft.notes
    if draft.status is not None:
        event.status = draft.status
    if draft.date:
        starts, ends = draft_to_datetimes(draft)
        if starts and ends:
            event.starts_at = starts
            event.ends_at = ends
    if draft.full_name or draft.phone:
        client = upsert_client(
            full_name=draft.full_name or event.client.full_name,
            phone=draft.phone or event.client.phone,
        )
        event.client = client
    if chat_id:
        event.telegram_chat_id = chat_id

    try:
        save_event(event)
    except OverlapError as exc:
        return str(exc)
    except EventValidationError as exc:
        return exc.detail
    return format_update_success(event)
