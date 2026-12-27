"""Storage of appointments."""

from datetime import datetime
from typing import Protocol

from nextchair.domain.entities.appointment import Appointment
from nextchair.domain.value_objects.ids import AppointmentId, CustomerId


class AppointmentRepository(Protocol):
    def lock_customer(self, customer_id: CustomerId) -> bool:
        """Serialize this customer's changes until the transaction ends. False if unknown."""
        ...

    def get(self, appointment_id: AppointmentId, customer_id: CustomerId) -> Appointment | None:
        """Return the appointment only if it belongs to the customer."""
        ...

    def find_by_key(self, idempotency_key: str) -> Appointment | None: ...

    def upcoming(self, customer_id: CustomerId, now: datetime) -> tuple[Appointment, ...]:
        """Booked appointments that have not started, earliest first."""
        ...

    def booked_from(self, now: datetime) -> tuple[Appointment, ...]:
        """Every customer's booked appointments that have not ended."""
        ...

    def add(self, appointment: Appointment) -> None:
        """Raise SlotTaken if the database finds an overlap."""
        ...

    def update(self, appointment: Appointment) -> None:
        """Save the next version. Raise ConcurrencyConflict or SlotTaken."""
        ...
