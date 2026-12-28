"""One thing, or several, that the customer wants changed about themselves (FR-43)."""

from dataclasses import dataclass
from enum import StrEnum
from uuid import UUID

from nextchair.domain.value_objects.ids import ProfessionalId, ServiceId
from nextchair.domain.value_objects.schedule import Weekday


class Fact(StrEnum):
    SERVICE = "service"
    PROFESSIONAL = "professional"
    DAYS = "days"
    TIME = "time"
    NOTES = "notes"


@dataclass(frozen=True, slots=True, kw_only=True)
class ProfileChange:
    # The name is stored with the customer and not in the profile.
    name: str | None = None
    usual_service_id: ServiceId | None = None
    preferred_professional_id: ProfessionalId | None = None
    avoided_professional_id: ProfessionalId | None = None
    preferred_days: frozenset[Weekday] = frozenset()
    # "morning", "afternoon" or "evening".
    preferred_time: str | None = None
    note: str | None = None
    forget: Fact | None = None
    # Limits "forget" to one professional, preferred or avoided.
    forgotten_id: UUID | None = None

    def __post_init__(self) -> None:
        # A checkpoint may give a set back as a list.
        object.__setattr__(self, "preferred_days", frozenset(self.preferred_days))

    @property
    def changes_profile(self) -> bool:
        return self != ProfileChange(name=self.name)
