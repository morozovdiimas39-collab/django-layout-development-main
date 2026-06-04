"""Даты в стиле Next `src/lib/dates.ts`."""
from __future__ import annotations

MONTHS = (
    "января",
    "февраля",
    "марта",
    "апреля",
    "мая",
    "июня",
    "июля",
    "августа",
    "сентября",
    "октября",
    "ноября",
    "декабря",
)


def format_date_ru(date_string: str | None) -> str:
    if not date_string:
        return "дата уточняется"
    s = str(date_string).strip()
    import re

    iso_match = re.match(r"^(\d{4})-(\d{2})-(\d{2})", s)
    if iso_match:
        year = int(iso_match.group(1))
        month_index = int(iso_match.group(2)) - 1
        day = int(iso_match.group(3))
        if 0 <= month_index < 12 and 1 <= day <= 31:
            return f"{day} {MONTHS[month_index]} {year}"
    ru_match = re.match(r"^(\d{1,2})[./-](\d{1,2})[./-](\d{4})$", s)
    if ru_match:
        day = int(ru_match.group(1))
        month_index = int(ru_match.group(2)) - 1
        year = int(ru_match.group(3))
        if 0 <= month_index < 12 and 1 <= day <= 31:
            return f"{day} {MONTHS[month_index]} {year}"
    return "дата уточняется"
