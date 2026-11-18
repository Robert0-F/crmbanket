from crm.models import Client
from crm.services.phone import normalize_phone


def upsert_client(
    *,
    full_name: str,
    phone: str | None = None,
    telegram_username: str | None = None,
    notes: str = "",
) -> Client:
    """Match by normalized phone when present, else create by full_name."""
    phone_n = normalize_phone(phone) if phone else None
    if phone_n:
        existing = Client.objects.filter(phone=phone_n).first()
        if existing:
            changed = False
            if full_name and existing.full_name != full_name:
                existing.full_name = full_name
                changed = True
            if telegram_username and existing.telegram_username != telegram_username:
                existing.telegram_username = telegram_username
                changed = True
            if notes and not existing.notes:
                existing.notes = notes
                changed = True
            if changed:
                existing.save()
            return existing

    return Client.objects.create(
        full_name=full_name,
        phone=phone_n,
        telegram_username=telegram_username,
        notes=notes or "",
    )
