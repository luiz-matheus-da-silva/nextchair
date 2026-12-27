"""When a professional works."""

from dataclasses import dataclass
from datetime import time
from enum import IntEnum

from nextchair.domain.errors import ValidationFailed
from nextchair.domain.value_objects.ids import ProfessionalId


class Weekday(IntEnum):
    # Same numbers as date.weekday().
    MONDAY = 0
    TUESDAY = 1
    WEDNESDAY = 2
    THURSDAY = 3
    FRIDAY = 4
    SATURDAY = 5
    SUNDAY = 6


@dataclass(frozen=True, slots=True)
class WorkingHours:
    """One weekly period in the shop's local time. A break is the gap between two periods."""

    professional_id: ProfessionalId
    weekday: Weekday
    starts_at: time
    ends_at: time

    def __post_init__(self) -> None:
        if self.ends_at <= self.starts_at:
            raise ValidationFailed("a working period must end after it starts")
