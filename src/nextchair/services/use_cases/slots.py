"""The availability check shared by booking and rescheduling."""

from datetime import datetime
from zoneinfo import ZoneInfo

from nextchair.domain.entities.catalog import Service
from nextchair.domain.rules.availability import Offer, TimeWindow, find_slots
from nextchair.domain.value_objects.ids import AppointmentId, CustomerId, ProfessionalId
from nextchair.services.errors import SlotUnavailable
from nextchair.services.ports.unit_of_work import UnitOfWork


def require_free_slot(
    uow: UnitOfWork,
    *,
    customer_id: CustomerId,
    service: Service,
    professional_id: ProfessionalId,
    start: datetime,
    now: datetime,
    zone: ZoneInfo,
    moving: AppointmentId | None = None,
) -> Offer:
    """Return the offer that starts exactly then, or raise with the closest alternatives."""
    catalog = uow.catalog.load()
    # An appointment being moved must not block its own new time.
    booked = tuple(a for a in uow.appointments.booked_from(now) if a.id != moving)
    local = start.astimezone(zone)
    result = find_slots(
        service=service,
        professionals=catalog.professionals,
        working_hours=catalog.working_hours,
        appointments=booked,
        day=local.date(),
        now=now,
        zone=zone,
        professional_id=professional_id,
        window=TimeWindow(local.time(), local.time().replace(second=59, microsecond=999999)),
        customer_busy=(a.period for a in booked if a.customer_id == customer_id),
    )
    if result.exact and result.offers[0].period.start == start:
        return result.offers[0]
    raise SlotUnavailable(result.offers)
