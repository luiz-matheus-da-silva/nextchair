"""Checks shared by the use cases that change an existing appointment."""

from datetime import datetime, timedelta

from nextchair.domain.entities.appointment import Appointment
from nextchair.domain.value_objects.ids import AppointmentId, CustomerId
from nextchair.services.errors import AppointmentNotFound, ConcurrencyConflict, TooLateToChange
from nextchair.services.ports.unit_of_work import UnitOfWork

NOTICE = timedelta(hours=2)  # FR-34


def load_own(
    uow: UnitOfWork, appointment_id: AppointmentId, customer_id: CustomerId
) -> Appointment:
    appointment = uow.appointments.get(appointment_id, customer_id)
    if appointment is None:
        raise AppointmentNotFound
    return appointment


def require_changeable(appointment: Appointment, expected_version: int, now: datetime) -> None:
    if appointment.version != expected_version:
        raise ConcurrencyConflict
    if appointment.period.start - now < NOTICE:
        raise TooLateToChange
