"""Book an appointment (FR-30). The caller has already obtained the customer's "yes"."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

from nextchair.domain.entities.appointment import Appointment
from nextchair.domain.entities.catalog import Service
from nextchair.domain.rules.availability import Offer
from nextchair.domain.value_objects.ids import (
    AppointmentId,
    CustomerId,
    ProfessionalId,
    ServiceId,
)
from nextchair.domain.value_objects.time_slot import TimeSlot
from nextchair.services.errors import (
    AppointmentLimitReached,
    CustomerAlreadyBooked,
    CustomerNotFound,
    IdempotencyKeyReused,
    PastBooking,
    SlotTaken,
    SlotUnavailable,
)
from nextchair.services.ports.clock import Clock
from nextchair.services.ports.unit_of_work import UnitOfWork, UnitOfWorkFactory
from nextchair.services.use_cases.slots import require_free_slot

MAX_UPCOMING = 3  # FR-36


@dataclass(frozen=True, slots=True)
class BookingRequest:
    # From the session, never from the conversation (NFR-01).
    customer_id: CustomerId
    professional_id: ProfessionalId
    service_id: ServiceId
    start: datetime
    idempotency_key: str


class BookAppointment:
    def __init__(self, unit_of_work: UnitOfWorkFactory, clock: Clock, zone: ZoneInfo) -> None:
        self._unit_of_work = unit_of_work
        self._clock = clock
        self._zone = zone

    def __call__(self, request: BookingRequest) -> Appointment:
        try:
            with self._unit_of_work() as uow:
                return self._book(uow, request)
        except SlotTaken:
            # A new transaction sees the winner and raises with alternatives. After a
            # deadlock the slot may still be free, and then this attempt books it.
            with self._unit_of_work() as uow:
                return self._book(uow, request)

    def _book(self, uow: UnitOfWork, request: BookingRequest) -> Appointment:
        # Locking first makes the limit and the repeated-key check safe under concurrency.
        if not uow.appointments.lock_customer(request.customer_id):
            raise CustomerNotFound

        existing = uow.appointments.find_by_key(request.idempotency_key)
        if existing is not None:
            return self._replay(existing, request)

        now = self._clock.now()
        if request.start <= now:
            raise PastBooking

        mine = uow.appointments.upcoming(request.customer_id, now)
        if len(mine) >= MAX_UPCOMING:
            raise AppointmentLimitReached

        service = self._service(uow, request.service_id)
        wanted = TimeSlot(
            request.start, request.start + timedelta(minutes=service.duration_minutes)
        )
        if any(wanted.overlaps(other.period) for other in mine):
            raise CustomerAlreadyBooked

        offer = self._require_slot(uow, request, service)
        appointment = Appointment(
            id=AppointmentId(uuid4()),
            customer_id=request.customer_id,
            professional_id=offer.professional_id,
            service_id=service.id,
            period=offer.period,
            idempotency_key=request.idempotency_key,
            created_at=now,
        )
        uow.appointments.add(appointment)
        uow.commit()
        return appointment

    def _require_slot(self, uow: UnitOfWork, request: BookingRequest, service: Service) -> Offer:
        return require_free_slot(
            uow,
            customer_id=request.customer_id,
            service=service,
            professional_id=request.professional_id,
            start=request.start,
            now=self._clock.now(),
            zone=self._zone,
        )

    @staticmethod
    def _service(uow: UnitOfWork, service_id: ServiceId) -> Service:
        for service in uow.catalog.load().services:
            if service.id == service_id:
                return service
        raise SlotUnavailable

    @staticmethod
    def _replay(existing: Appointment, request: BookingRequest) -> Appointment:
        same = (
            existing.customer_id == request.customer_id
            and existing.professional_id == request.professional_id
            and existing.service_id == request.service_id
            and existing.period.start == request.start
        )
        if not same:
            raise IdempotencyKeyReused
        return existing
