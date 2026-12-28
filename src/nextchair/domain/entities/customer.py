"""The customer and their long-term preferences."""

from collections.abc import Hashable
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum

from nextchair.domain.entities.entity import Entity
from nextchair.domain.errors import ValidationFailed
from nextchair.domain.validation import require_aware, require_text
from nextchair.domain.value_objects.ids import CustomerId, ProfessionalId, ServiceId
from nextchair.domain.value_objects.profile_change import Fact, ProfileChange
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
    # Not offered unless the customer asks for them by name.
    avoided_professional_ids: frozenset[ProfessionalId] = frozenset()
    preferred_days: frozenset[Weekday] = frozenset()
    preferred_time: TimeOfDay | None = None
    notes: str | None = None
    # Two channels can edit the same profile, so an outdated change is rejected (NFR-11).
    version: int = 1

    def __post_init__(self) -> None:
        require_aware(self.updated_at)
        if self.version < 1:
            raise ValidationFailed("a version starts at 1")
        if self.preferred_professional_id in self.avoided_professional_ids:
            raise ValidationFailed("a professional cannot be both preferred and avoided")

    def apply(self, change: ProfileChange, now: datetime) -> "CustomerProfile":
        """The profile after the change: itself when nothing differs, else a new version."""
        preferred = self.preferred_professional_id
        avoided = self.avoided_professional_ids
        usual = change.usual_service_id or self.usual_service_id
        days = change.preferred_days or self.preferred_days
        time = TimeOfDay(change.preferred_time) if change.preferred_time else self.preferred_time
        notes = self.notes
        if change.note and change.note not in (notes or ""):
            notes = f"{notes}; {change.note}" if notes else change.note
        if wanted := change.preferred_professional_id:
            preferred, avoided = wanted, avoided - {wanted}
        if unwanted := change.avoided_professional_id:
            avoided = avoided | {unwanted}
            preferred = None if preferred == unwanted else preferred

        match change.forget:
            case Fact.SERVICE:
                usual = None
            case Fact.DAYS:
                days = frozenset()
            case Fact.TIME:
                time = None
            case Fact.NOTES:
                notes = None
            case Fact.PROFESSIONAL if change.forgotten_id:
                avoided = frozenset(p for p in avoided if p != change.forgotten_id)
                preferred = None if preferred == change.forgotten_id else preferred
            case Fact.PROFESSIONAL:
                preferred = None

        changed = replace(
            self,
            usual_service_id=usual,
            preferred_professional_id=preferred,
            avoided_professional_ids=avoided,
            preferred_days=days,
            preferred_time=time,
            notes=notes,
        )
        facts = (
            "usual_service_id",
            "preferred_professional_id",
            "avoided_professional_ids",
            "preferred_days",
            "preferred_time",
            "notes",
        )
        if all(getattr(changed, fact) == getattr(self, fact) for fact in facts):
            return self
        return replace(changed, updated_at=now, version=self.version + 1)
