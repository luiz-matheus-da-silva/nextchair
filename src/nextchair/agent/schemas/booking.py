"""What the graph remembers about a change that is not written yet."""

from dataclasses import dataclass
from datetime import date, datetime, time
from enum import StrEnum

from nextchair.domain.entities.customer import TimeOfDay
from nextchair.domain.rules.availability import Offer
from nextchair.domain.value_objects.ids import AppointmentId, ProfessionalId, ServiceId


class Action(StrEnum):
    BOOK = "book"
    RESCHEDULE = "reschedule"
    CANCEL = "cancel"


@dataclass(frozen=True, slots=True)
class Draft:
    service_id: ServiceId | None = None
    professional_id: ProfessionalId | None = None
    day: date | None = None
    at: time | None = None
    time_of_day: TimeOfDay | None = None
    action: Action = Action.BOOK
    # Only for a change to an existing appointment.
    appointment_id: AppointmentId | None = None
    current_start: datetime | None = None
    # The version the customer was shown, so an outdated change is rejected (NFR-11).
    version: int | None = None


@dataclass(frozen=True, slots=True)
class Proposal:
    offer: Offer
    # Created before the confirmation, so a repeated write reuses it (NFR-04).
    idempotency_key: str
