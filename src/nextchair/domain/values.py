"""Immutable values that are valid from the moment they exist."""

from dataclasses import dataclass
from datetime import datetime

from nextchair.domain.errors import ValidationFailed


def require_aware(moment: datetime) -> None:
    # A time without a zone would be read in the server's zone (FR-13).
    if moment.utcoffset() is None:
        raise ValidationFailed("a date-time needs a time zone")


def require_text(value: str, field: str) -> None:
    if not value.strip():
        raise ValidationFailed(f"{field} cannot be blank")


@dataclass(frozen=True, slots=True)
class Money:
    # Integer cents, because floats cannot represent most amounts exactly.
    cents: int
    currency: str

    def __post_init__(self) -> None:
        if self.cents < 0:
            raise ValidationFailed("an amount cannot be negative")
        if len(self.currency) != 3 or not (self.currency.isalpha() and self.currency.isupper()):
            raise ValidationFailed("a currency is a three-letter ISO 4217 code")


@dataclass(frozen=True, slots=True)
class TimeSlot:
    """Half-open interval [start, end), the same convention as PostgreSQL ranges."""

    start: datetime
    end: datetime

    def __post_init__(self) -> None:
        require_aware(self.start)
        require_aware(self.end)
        if self.end <= self.start:
            raise ValidationFailed("a slot must end after it starts")

    def overlaps(self, other: "TimeSlot") -> bool:
        return self.start < other.end and other.start < self.end
