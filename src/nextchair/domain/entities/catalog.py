"""What the shop offers and who performs it."""

from collections.abc import Hashable
from dataclasses import dataclass

from nextchair.domain.entities.entity import Entity
from nextchair.domain.errors import ValidationFailed
from nextchair.domain.validation import require_text
from nextchair.domain.value_objects.ids import ProfessionalId, ServiceId
from nextchair.domain.value_objects.money import Money


@dataclass(frozen=True, slots=True, eq=False)
class Service(Entity):
    @property
    def identity(self) -> Hashable:
        return self.id

    id: ServiceId
    name: str
    duration_minutes: int
    price: Money
    active: bool = True

    def __post_init__(self) -> None:
        require_text(self.name, "name")
        if self.duration_minutes <= 0:
            raise ValidationFailed("a duration must be positive")


@dataclass(frozen=True, slots=True, eq=False)
class Professional(Entity):
    @property
    def identity(self) -> Hashable:
        return self.id

    id: ProfessionalId
    name: str
    # Only these services may be offered with this professional (FR-24).
    service_ids: frozenset[ServiceId] = frozenset()
    active: bool = True

    def __post_init__(self) -> None:
        require_text(self.name, "name")
