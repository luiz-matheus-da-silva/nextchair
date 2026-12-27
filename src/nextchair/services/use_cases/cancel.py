"""Cancel an appointment (FR-33). The caller has already obtained the customer's "yes"."""

from nextchair.domain.entities.appointment import Appointment, AppointmentStatus
from nextchair.domain.value_objects.ids import AppointmentId, CustomerId
from nextchair.services.ports.clock import Clock
from nextchair.services.ports.unit_of_work import UnitOfWorkFactory
from nextchair.services.use_cases.changes import load_own, require_changeable


class CancelAppointment:
    def __init__(self, unit_of_work: UnitOfWorkFactory, clock: Clock) -> None:
        self._unit_of_work = unit_of_work
        self._clock = clock

    def __call__(
        self, customer_id: CustomerId, appointment_id: AppointmentId, *, expected_version: int
    ) -> Appointment:
        with self._unit_of_work() as uow:
            appointment = load_own(uow, appointment_id, customer_id)
            # Saying "yes" twice is not an error (NFR-04).
            if appointment.status is AppointmentStatus.CANCELLED:
                return appointment
            now = self._clock.now()
            require_changeable(appointment, expected_version, now)
            cancelled = appointment.cancel(at=now)
            uow.appointments.update(cancelled)
            uow.commit()
            return cancelled
