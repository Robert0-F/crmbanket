"""Deterministic Russian keyword parser for Telegram booking messages."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, time
from decimal import Decimal, InvalidOperation
from zoneinfo import ZoneInfo

from django.utils import timezone

MOSCOW = ZoneInfo("Europe/Moscow")

KEY_MAP = {
    "клиент": "full_name",
    "имя": "full_name",
    "фио": "full_name",
    "телефон": "phone",
    "тел": "phone",
    "phone": "phone",
    "дата": "date",
    "день": "date",
    "время": "time",
    "гости": "guests",
    "человек": "guests",
    "кол-во": "guests",
    "количество": "guests",
    "средний чек": "avg_check",
    "чек": "avg_check",
    "сумма": "banquet_total",
    "банкет": "banquet_total",
    "итог": "banquet_total",
    "название": "title",
    "тип": "title",
    "событие": "title",
    "заметка": "notes",
    "комментарий": "notes",
    "статус": "status",
}


@dataclass
class BookingDraft:
    full_name: str | None = None
    phone: str | None = None
    date: str | None = None
    time: str | None = None
    guests: int | None = None
    avg_check: Decimal | None = None
    banquet_total: Decimal | None = None
    title: str | None = None
    notes: str | None = None
    status: str | None = None
    update_id: int | None = None
    raw_fields: dict = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    @property
    def revenue_mode(self) -> str:
        if self.banquet_total is not None:
            return "banquet_total"
        return "avg_check"


def _parse_money(value: str) -> Decimal | None:
    cleaned = value.replace(" ", "").replace("\u00a0", "").replace(",", ".")
    cleaned = re.sub(r"[^\d.]", "", cleaned)
    if not cleaned:
        return None
    try:
        return Decimal(cleaned)
    except InvalidOperation:
        return None


def _parse_date(value: str):
    value = value.strip()
    for fmt in ("%d.%m.%Y", "%d.%m.%y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def _parse_time(value: str):
    value = value.strip().replace(".", ":")
    for fmt in ("%H:%M", "%H:%M:%S", "%H"):
        try:
            return datetime.strptime(value, fmt).time()
        except ValueError:
            continue
    return None


def parse_message(text: str) -> BookingDraft:
    draft = BookingDraft()
    if not text or not text.strip():
        draft.errors.append("Пустое сообщение.")
        return draft

    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    first = lines[0].lower()
    update_match = re.match(r"^(обновить|update)\s+(\d+)\b", first, re.I)
    if update_match:
        draft.update_id = int(update_match.group(2))
        lines = lines[1:]

    # Also support single-line key:value separated by ;
    if len(lines) == 1 and (";" in lines[0] or "," in lines[0] and ":" in lines[0]):
        parts = re.split(r"[;\n]", lines[0])
        lines = [p.strip() for p in parts if p.strip()]

    for line in lines:
        key = None
        value = None
        lower = line.lower()
        # Prefer known aliases so times like "время 17:00" are not split on ':'
        for alias in sorted(KEY_MAP.keys(), key=len, reverse=True):
            if lower.startswith(alias + ":"):
                key = alias
                value = line[len(alias) + 1 :].strip()
                break
            if lower.startswith(alias + " "):
                key = alias
                value = line[len(alias) :].strip()
                break
        if not key or value is None:
            continue

        field = KEY_MAP.get(key)
        if not field:
            continue
        draft.raw_fields[field] = value

        if field == "full_name":
            draft.full_name = value
        elif field == "phone":
            draft.phone = value
        elif field == "date":
            draft.date = value
        elif field == "time":
            draft.time = value
        elif field == "guests":
            digits = re.sub(r"\D", "", value)
            draft.guests = int(digits) if digits else None
        elif field == "avg_check":
            draft.avg_check = _parse_money(value)
        elif field == "banquet_total":
            draft.banquet_total = _parse_money(value)
        elif field == "title":
            draft.title = value
        elif field == "notes":
            draft.notes = value
        elif field == "status":
            v = value.lower().strip()
            if v in ("draft", "черновик"):
                draft.status = "draft"
            elif v in ("booked", "бронь", "забронирован"):
                draft.status = "booked"

    return draft


def draft_to_datetimes(draft: BookingDraft):
    """Return (starts_at, ends_at) aware UTC-compatible datetimes in Moscow wall time."""
    if not draft.date:
        return None, None
    d = _parse_date(draft.date)
    if d is None:
        return None, None
    if draft.time:
        t = _parse_time(draft.time)
        if t is None:
            return None, None
        start_local = datetime.combine(d, t, tzinfo=MOSCOW)
        end_local = datetime.combine(d, time(23, 0), tzinfo=MOSCOW)
        if end_local <= start_local:
            end_local = start_local.replace(hour=min(start_local.hour + 5, 23))
    else:
        start_local = datetime.combine(d, time(18, 0), tzinfo=MOSCOW)
        end_local = datetime.combine(d, time(23, 0), tzinfo=MOSCOW)
    return start_local, end_local


EXAMPLE = (
    "Пример:\n"
    "Клиент: Иван Петров\n"
    "Телефон: +79001234567\n"
    "Дата: 05.12.2026\n"
    "Гости: 80\n"
    "Средний чек: 4500\n"
    "Тип: Свадьба"
)


def validate_create_draft(draft: BookingDraft) -> list[str]:
    errors = list(draft.errors)
    if draft.update_id:
        return errors
    if not draft.full_name:
        errors.append("Не указан клиент (имя/ФИО).")
    if not draft.date:
        errors.append("Не указана дата.")
    else:
        starts, ends = draft_to_datetimes(draft)
        if starts is None:
            errors.append("Не удалось разобрать дату/время.")
    if draft.banquet_total is None and draft.avg_check is None and draft.guests is None:
        # soft: allow draft without money
        pass
    return errors
