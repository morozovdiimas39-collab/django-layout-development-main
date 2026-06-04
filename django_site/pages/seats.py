"""Логика счётчика мест как в `src/components/ui/seats-counter.tsx`."""
from __future__ import annotations

import re
from datetime import date

from django.utils import timezone


def _parse_iso_date(s: str | None) -> date | None:
    if not s:
        return None
    raw = str(s).strip()
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", raw)
    if not m:
        return None
    try:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return date(y, mo, d)
    except ValueError:
        return None


def seats_remaining(
    trial_raw: str | None,
    *,
    max_seats: int = 12,
    min_seats: int = 2,
) -> int:
    """Оставшиеся места по дате пробного/старта (дата из контента, формат ISO YYYY-MM-DD)."""
    trial_d = _parse_iso_date(trial_raw)
    if not trial_d:
        return max_seats
    today = timezone.now().date()
    days_until = max(0, (trial_d - today).days)
    if days_until <= 0:
        return min_seats
    total_days = 30
    progress = max(0.0, min(1.0, 1.0 - (days_until / total_days)))
    seats = max(min_seats, round(max_seats - (progress * (max_seats - min_seats))))
    return int(seats)
