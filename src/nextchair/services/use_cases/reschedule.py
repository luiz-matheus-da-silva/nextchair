"""Move an appointment (FR-32). One transaction, so a failure keeps the old slot."""

from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from nextchair.domain.entities.appointment import Appointment, AppointmentStatus
from nextchair.domain.value_objects.ids import AppointmentId, CustomerId
from nextchair.services.errors import CustomerNotFound, SlotTaken, SlotUnavailable
from nextchair.services.ports.clock import Clock
from nextchair.services.ports.unit_of_work import UnitOfWork, UnitOfWorkFactory
from nextchair.services.use_cases.changes import load_own, require_changeable
from nextchair.services.use_cases.slots import require_free_slot


@dataclass(frozen=True, slots=True)
class RescheduleRequest:
    customer_id: CustomerId
    appointment_id: AppointmentId
    start: datetime
    expected_version: int


class RescheduleAppointment:
    def __init__(self, unit_of_work: UnitOfWorkFactory, clock: Clock, zone: ZoneInfo) -> None:
        self._unit_of_work = unit_of_work
        self._clock = clock
        self._zone = zone

    def __call__(self, request: RescheduleRequest) -> Appointment:
        try:
            with self._unit_of_work() as uow:
                return self._move(uow, request)
        except SlotTaken:
            # A new transaction sees the winner and raises with alternatives. After a
            # deadlock the slot may still be free, and then this attempt moves it.
            with self._unit_of_work() as uow:
                return self._move(uow, request)

    def _move(self, uow: UnitOfWork, request: RescheduleRequest) -> Appointment:
        if not uow.appointments.lock_customer(request.customer_id):
            raise CustomerNotFound
        appointment = load_own(uow, request.appointment_id, request.customer_id)
        booked = appointment.status is AppointmentStatus.BOOKED
        # Already there: a repeated confirmation (NFR-04).
        if booked and appointment.period.start == request.start:
            return appointment

        now = self._clock.now()
        require_changeable(appointment, request.expected_version, now)

        services = {s.id: s for s in uow.catalog.load().services}
        service = services.get(appointment.service_id)
        if service is None:
            raise SlotUnavailable
        offer = require_free_slot(
            uow,
            customer_id=request.customer_id,
            service=service,
            professional_id=appointment.professional_id,
            start=request.start,
            now=now,
            zone=self._zone,
            moving=appointment.id,
        )
        moved = appointment.reschedule(offer.period)
        uow.appointments.update(moved)
        uow.commit()
        return moved
