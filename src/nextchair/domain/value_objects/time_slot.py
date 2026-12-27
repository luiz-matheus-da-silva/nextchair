"""A period of time."""

from dataclasses import dataclass
from datetime import datetime

from nextchair.domain.errors import ValidationFailed
from nextchair.domain.validation import require_aware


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
