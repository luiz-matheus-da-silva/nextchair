"""Read the catalogue and search free slots for one customer (FR-20, FR-21)."""

from datetime import date
from zoneinfo import ZoneInfo

from nextchair.domain.rules.availability import SlotSearch, TimeWindow, find_slots
from nextchair.domain.value_objects.ids import (
    AppointmentId,
    CustomerId,
    ProfessionalId,
    ServiceId,
)
from nextchair.services.ports.catalog import Catalog
from nextchair.services.ports.clock import Clock
from nextchair.services.ports.unit_of_work import UnitOfWorkFactory


class Availability:
    def __init__(self, unit_of_work: UnitOfWorkFactory, clock: Clock, zone: ZoneInfo) -> None:
        self._unit_of_work = unit_of_work
        self._clock = clock
        self._zone = zone

    def catalog(self) -> Catalog:
        with self._unit_of_work() as uow:
            return uow.catalog.load()

    def search(
        self,
        customer_id: CustomerId,
        service_id: ServiceId,
        day: date,
        *,
        professional_id: ProfessionalId | None = None,
        window: TimeWindow | None = None,
        moving: AppointmentId | None = None,
    ) -> SlotSearch:
        now = self._clock.now()
        with self._unit_of_work() as uow:
            catalog = uow.catalog.load()
            # An appointment being moved must not block its own new time.
            booked = tuple(a for a in uow.appointments.booked_from(now) if a.id != moving)
            profile = uow.customers.get_profile(customer_id)
        service = next(s for s in catalog.services if s.id == service_id)
        professionals = catalog.professionals
        # Asking for someone by name outranks having asked not to be offered them.
        if profile and professional_id is None:
            avoided = profile.avoided_professional_ids
            professionals = tuple(p for p in professionals if p.id not in avoided)
        return find_slots(
            service=service,
            professionals=professionals,
            working_hours=catalog.working_hours,
            appointments=booked,
            day=day,
            now=now,
            zone=self._zone,
            professional_id=professional_id,
            window=window,
            customer_busy=(a.period for a in booked if a.customer_id == customer_id),
        )
