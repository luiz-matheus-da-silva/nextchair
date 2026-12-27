"""The customer and their long-term preferences."""

from collections.abc import Hashable
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from nextchair.domain.entities.entity import Entity
from nextchair.domain.errors import ValidationFailed
from nextchair.domain.validation import require_aware, require_text
from nextchair.domain.value_objects.ids import CustomerId, ProfessionalId, ServiceId
from nextchair.domain.value_objects.schedule import Weekday


class TimeOfDay(StrEnum):
    MORNING = "morning"
    AFTERNOON = "afternoon"
    EVENING = "evening"


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class Customer(Entity):
    @property
    def identity(self) -> Hashable:
        return self.id

    id: CustomerId
    created_at: datetime
    # None means "not asked yet": the name is required only for the first booking (FR-02).
    name: str | None = None

    def __post_init__(self) -> None:
        require_aware(self.created_at)
        if self.name is not None:
            require_text(self.name, "name")


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class CustomerProfile(Entity):
    """Long-term preferences (FR-41). None or empty means the customer has not said."""

    @property
    def identity(self) -> Hashable:
        return self.customer_id

    customer_id: CustomerId
    updated_at: datetime
    usual_service_id: ServiceId | None = None
    preferred_professional_id: ProfessionalId | None = None
    preferred_days: frozenset[Weekday] = frozenset()
    preferred_time: TimeOfDay | None = None
    notes: str | None = None
    # Two channels can edit the same profile, so an outdated change is rejected (NFR-11).
    version: int = 1

    def __post_init__(self) -> None:
        require_aware(self.updated_at)
        if self.version < 1:
            raise ValidationFailed("a version starts at 1")
