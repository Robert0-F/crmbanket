import re


def normalize_phone(raw: str | None) -> str | None:
    """Normalize RU phones: strip junk, map 8XXXXXXXXXX → +7XXXXXXXXXX."""
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None
    digits = re.sub(r"\D", "", s)
    if not digits:
        return s
    if len(digits) == 11 and digits.startswith("8"):
        return f"+7{digits[1:]}"
    if len(digits) == 11 and digits.startswith("7"):
        return f"+{digits}"
    if len(digits) == 10:
        return f"+7{digits}"
    if s.startswith("+") and digits:
        return f"+{digits}"
    return f"+{digits}" if digits else s
