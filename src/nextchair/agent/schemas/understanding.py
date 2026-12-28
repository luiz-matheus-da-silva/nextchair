"""What one customer message means (FR-10, FR-11)."""

import re
from dataclasses import dataclass
from datetime import date, time
from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from nextchair.domain.entities.customer import TimeOfDay
from nextchair.domain.value_objects.ids import ProfessionalId, ServiceId
from nextchair.domain.value_objects.profile_change import ProfileChange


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
    """The model reports what was said. It never calculates a date.

    Invalid output fails validation, so the client retries and then uses the fallback model.
    Ranges are checked here and not in the JSON schema, which not every provider supports.
    """

    model_config = ConfigDict(extra="forbid")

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
    topic: Literal["services", "prices", "durations", "professionals", "hours", "other"] | None = (
        None
    )
    customer_name: str | None = None
    change: Literal["set", "remove", "avoid", "view"] | None = None
    about: Literal["service", "professional", "days", "time", "notes"] | None = None
    preferred_days: list[DayName] | None = None
    note: str | None = None
    choice: int | None = Field(default=None, description="Number of an offered time")

    @field_validator(
        "service",
        "professional",
        "weekday",
        "time",
        "day",
        "customer_name",
        "topic",
        "change",
        "about",
        "note",
        mode="before",
    )
    @classmethod
    def _blank_is_missing(cls, value: object) -> object:
        # Small models often write "" or "null" for a field they should leave out.
        if isinstance(value, str) and value.strip().casefold() in ("", "null", "none"):
            return None
        return value

    @field_validator("service", "professional", "customer_name")
    @classmethod
    def _short_name(cls, value: str | None) -> str | None:
        if value is not None and len(value) > 80:
            raise ValueError("a name is short")
        return value

    @field_validator("note")
    @classmethod
    def _short_note(cls, value: str | None) -> str | None:
        if value is not None and len(value) > 200:
            raise ValueError("a note is at most 200 characters")
        return value

    @field_validator("choice")
    @classmethod
    def _offered_number(cls, value: int | None) -> int | None:
        # A model may write 0 for "no choice".
        if value == 0:
            return None
        if value is not None and not 1 <= value <= 3:
            raise ValueError("at most three times are offered")
        return value

    @field_validator("time")
    @classmethod
    def _clock_time(cls, value: str | None) -> str | None:
        if value is not None and not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", value):
            raise ValueError("a time is HH:MM on a 24-hour clock")
        return value

    @model_validator(mode="after")
    def _consistent_day(self) -> Self:
        if self.day in ("weekday", "next_weekday"):
            if self.weekday is None:
                raise ValueError("this kind of day needs a weekday")
        else:
            self.weekday = None
        if self.day == "calendar":
            if self.day_of_month is None or not 1 <= self.day_of_month <= 31:
                raise ValueError("a calendar day needs a day_of_month from 1 to 31")
            if self.month is not None and not 1 <= self.month <= 12:
                raise ValueError("a month is from 1 to 12")
        else:
            self.day_of_month = self.month = None
        return self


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
    customer_name: str | None = None
    choice: int | None = None
    topic: str | None = None
    # "The usual", found by code and filled in from the profile (FR-42).
    usual: bool = False
    profile_view: bool = False
    profile_change: ProfileChange | None = None
    # Set by code, without a model, for a reply that only answers us.
    bare: Literal["clarify", "yes_no", "greeting", "any_time"] | None = None

    def __post_init__(self) -> None:
        # A checkpoint gives tuples back as lists.
        object.__setattr__(self, "unknown_names", tuple(self.unknown_names))
