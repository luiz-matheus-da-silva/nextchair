"""What one customer message means (FR-10, FR-11)."""

from dataclasses import dataclass
from datetime import date, time
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field

from nextchair.domain.entities.customer import TimeOfDay
from nextchair.domain.value_objects.ids import ProfessionalId, ServiceId


class Intent(StrEnum):
    BOOK = "book"
    RESCHEDULE = "reschedule"
    CANCEL = "cancel"
    LIST = "list"
    QUESTION = "question"
    PROFILE_UPDATE = "profile_update"
    OTHER = "other"


DayName = Literal["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


class Understanding(BaseModel):
    """The model reports what was said. It never calculates a date."""

    intent: Intent
    service: str | None = Field(default=None, description="Service name from the list")
    professional: str | None = Field(default=None, description="Professional name from the list")
    day: (
        Literal["today", "tomorrow", "day_after_tomorrow", "weekday", "next_weekday", "calendar"]
        | None
    ) = Field(default=None, description="How the customer named the day")
    weekday: DayName | None = None
    day_of_month: int | None = None
    month: int | None = None
    time: str | None = Field(default=None, description="Exact time as HH:MM, 24-hour clock")
    time_of_day: TimeOfDay | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class CustomerRequest:
    """The same message after code has checked names and calculated the date."""

    intent: Intent
    service_id: ServiceId | None = None
    professional_id: ProfessionalId | None = None
    # Names the shop does not have, so that the reply can say so (AC-08).
    unknown_names: tuple[str, ...] = ()
    day: date | None = None
    at: time | None = None
    time_of_day: TimeOfDay | None = None
