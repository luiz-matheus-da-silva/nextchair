"""What the graph remembers about a booking that is not written yet."""

from dataclasses import dataclass
from datetime import date, time

from nextchair.domain.entities.customer import TimeOfDay
from nextchair.domain.rules.availability import Offer
from nextchair.domain.value_objects.ids import ProfessionalId, ServiceId


@dataclass(frozen=True, slots=True)
class Draft:
    service_id: ServiceId | None = None
    professional_id: ProfessionalId | None = None
    day: date | None = None
    at: time | None = None
    time_of_day: TimeOfDay | None = None


@dataclass(frozen=True, slots=True)
class Proposal:
    offer: Offer
    # Created before the confirmation, so a repeated write reuses it (NFR-04).
    idempotency_key: str
