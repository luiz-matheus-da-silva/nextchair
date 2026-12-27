"""List the customer's upcoming appointments (FR-31)."""

from nextchair.domain.entities.appointment import Appointment
from nextchair.domain.value_objects.ids import CustomerId
from nextchair.services.ports.clock import Clock
from nextchair.services.ports.unit_of_work import UnitOfWorkFactory


class ListUpcomingAppointments:
    def __init__(self, unit_of_work: UnitOfWorkFactory, clock: Clock) -> None:
        self._unit_of_work = unit_of_work
        self._clock = clock

    def __call__(self, customer_id: CustomerId) -> tuple[Appointment, ...]:
        with self._unit_of_work() as uow:
            return uow.appointments.upcoming(customer_id, self._clock.now())
