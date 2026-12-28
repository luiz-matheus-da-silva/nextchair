"""A booking and the changes its state allows."""

from collections.abc import Hashable
from dataclasses import dataclass, replace
from datetime import datetime
from enum import StrEnum

from nextchair.domain.entities.entity import Entity
from nextchair.domain.errors import InvalidTransition, ValidationFailed
from nextchair.domain.validation import require_aware, require_text
from nextchair.domain.value_objects.ids import AppointmentId, CustomerId, ProfessionalId, ServiceId
from nextchair.domain.value_objects.time_slot import TimeSlot


class AppointmentStatus(StrEnum):
    BOOKED = "booked"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True, kw_only=True, eq=False)
class Appointment(Entity):
    @property
    def identity(self) -> Hashable:
        return self.id

    id: AppointmentId
    customer_id: CustomerId
    professional_id: ProfessionalId
    service_id: ServiceId
    period: TimeSlot
    # Stops a repeated confirmation from booking twice (NFR-04).
    idempotency_key: str
    created_at: datetime
    status: AppointmentStatus = AppointmentStatus.BOOKED
    cancelled_at: datetime | None = None
    # Lets the repository reject a change made from an outdated copy (NFR-11).
    version: int = 1

    def __post_init__(self) -> None:
        require_aware(self.created_at)
        require_text(self.idempotency_key, "idempotency_key")
        if self.version < 1:
            raise ValidationFailed("a version starts at 1")
        if (self.status is AppointmentStatus.CANCELLED) != (self.cancelled_at is not None):
            raise ValidationFailed("only a cancelled appointment has a cancellation time")
        if self.cancelled_at is not None:
            require_aware(self.cancelled_at)

    def cancel(self, *, at: datetime) -> "Appointment":
        """Cancel and keep the record (FR-33)."""
        self._require_booked()
        return replace(
            self,
            status=AppointmentStatus.CANCELLED,
            cancelled_at=at,
            version=self.version + 1,
        )

    def reschedule(
        self, period: TimeSlot, professional_id: ProfessionalId | None = None
    ) -> "Appointment":
        """Move to another slot (FR-32). Availability is checked by the use case."""
        self._require_booked()
        return replace(
            self,
            period=period,
            professional_id=professional_id or self.professional_id,
            version=self.version + 1,
        )

    def _require_booked(self) -> None:
        if self.status is not AppointmentStatus.BOOKED:
            raise InvalidTransition("a cancelled appointment cannot change")
