"""Small shared helpers (date parsing) for sota-scout."""
from __future__ import annotations

from datetime import datetime, timezone


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def parse_dt(value: str | None) -> datetime | None:
    """Parse a GitHub ISO-8601 timestamp ('2024-01-02T03:04:05Z')."""
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        return None


def days_since(value: str | None, now: datetime | None = None) -> float | None:
    dt = parse_dt(value)
    if dt is None:
        return None
    now = now or now_utc()
    return max(0.0, (now - dt).total_seconds() / 86400.0)
