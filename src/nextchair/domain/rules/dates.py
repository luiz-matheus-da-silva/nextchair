"""Turns what the customer said about a day into a date (FR-13)."""

from dataclasses import dataclass
from datetime import date, timedelta
from enum import StrEnum

from nextchair.domain.value_objects.schedule import Weekday


class DateKind(StrEnum):
    TODAY = "today"
    TOMORROW = "tomorrow"
    DAY_AFTER_TOMORROW = "day_after_tomorrow"
    WEEKDAY = "weekday"  # "Friday": the first one from today, today included
    NEXT_WEEKDAY = "next_weekday"  # "next Friday": the first one after today
    CALENDAR = "calendar"  # "the 20th", "March 3"


@dataclass(frozen=True, slots=True)
class DateReference:
    kind: DateKind
    weekday: Weekday | None = None
    day: int | None = None
    month: int | None = None


_OFFSETS = {DateKind.TODAY: 0, DateKind.TOMORROW: 1, DateKind.DAY_AFTER_TOMORROW: 2}


def resolve_date(reference: DateReference, today: date) -> date | None:
    """Return None when the date is incomplete or does not exist, so that it gets asked."""
    if reference.kind in _OFFSETS:
        return today + timedelta(days=_OFFSETS[reference.kind])
    if reference.kind is DateKind.CALENDAR:
        return _next_calendar_date(reference.day, reference.month, today)
    if reference.weekday is None:
        return None
    ahead = (reference.weekday - today.weekday()) % 7
    if ahead == 0 and reference.kind is DateKind.NEXT_WEEKDAY:
        ahead = 7
    return today + timedelta(days=ahead)


def _next_calendar_date(day: int | None, month: int | None, today: date) -> date | None:
    if day is None:
        return None
    # A year of months covers "the 5th", and two years cover a day and month already past.
    for offset in range(25):
        year, index = divmod(today.month - 1 + offset, 12)
        if month is not None and index + 1 != month:
            continue
        try:
            candidate = date(today.year + year, index + 1, day)
        except ValueError:
            continue
        if candidate >= today:
            return candidate
    return None
