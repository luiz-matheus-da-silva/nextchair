"""When unfinished work is too old to act on (FR-47)."""

from collections.abc import Mapping
from datetime import datetime, timedelta
from typing import Any

IDLE_LIMIT = timedelta(minutes=30)


def is_unfinished(values: Mapping[str, Any], *, waiting: bool) -> bool:
    """A question awaiting "yes", or details that a later message would add to."""
    return waiting or any(values.get(key) for key in ("draft", "offered", "choices", "change"))


def has_expired(last_turn_at: datetime | None, now: datetime) -> bool:
    return last_turn_at is not None and now - last_turn_at > IDLE_LIMIT
