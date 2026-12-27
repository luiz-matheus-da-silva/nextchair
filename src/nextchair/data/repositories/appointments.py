"""PostgreSQL adapter for appointments."""

from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

from psycopg import errors
from sqlalchemy import Connection, func, insert, select, update
from sqlalchemy.dialects.postgresql import Range
from sqlalchemy.exc import IntegrityError, OperationalError

from nextchair.data.tables import appointment, customer
from nextchair.domain.entities.appointment import Appointment, AppointmentStatus
from nextchair.domain.value_objects.ids import (
    AppointmentId,
    CustomerId,
    ProfessionalId,
    ServiceId,
)
from nextchair.domain.value_objects.time_slot import TimeSlot
from nextchair.services.errors import (
    ConcurrencyConflict,
    CustomerAlreadyBooked,
    IdempotencyKeyReused,
    SlotTaken,
)


@contextmanager
def _business_errors() -> Iterator[None]:
    """Turn database rejections into the errors the use cases understand."""
    try:
        yield
    except IntegrityError as error:
        cause = error.orig
        name = cause.diag.constraint_name if isinstance(cause, errors.Error) else None
        if name == "no_professional_overlap":
            raise SlotTaken from error
        if name == "no_customer_overlap":
            raise CustomerAlreadyBooked from error
        if name == "appointment_idempotency_key_key":
            raise IdempotencyKeyReused from error
        raise
    except OperationalError as error:
        # Two inserts checking the same exclusion constraint can deadlock: one of them loses.
        if isinstance(error.orig, errors.DeadlockDetected):
            raise SlotTaken from error
        raise


class SqlAppointmentRepository:
    def __init__(self, connection: Connection, zone: ZoneInfo) -> None:
        self._connection = connection
        self._zone = zone

    def lock_customer(self, customer_id: CustomerId) -> bool:
        query = select(customer.c.id).where(customer.c.id == customer_id).with_for_update()
        return self._connection.execute(query).first() is not None

    def get(self, appointment_id: AppointmentId, customer_id: CustomerId) -> Appointment | None:
        # Ownership is part of the query, not a later check (constitution, rule 5).
        found = self._find(
            appointment.c.id == appointment_id, appointment.c.customer_id == customer_id
        )
        return found[0] if found else None

    def find_by_key(self, idempotency_key: str) -> Appointment | None:
        found = self._find(appointment.c.idempotency_key == idempotency_key)
        return found[0] if found else None

    def upcoming(self, customer_id: CustomerId, now: datetime) -> tuple[Appointment, ...]:
        return self._find(
            appointment.c.customer_id == customer_id,
            appointment.c.status == AppointmentStatus.BOOKED,
            func.lower(appointment.c.period) > now,
        )

    def booked_from(self, now: datetime) -> tuple[Appointment, ...]:
        return self._find(
            appointment.c.status == AppointmentStatus.BOOKED,
            func.upper(appointment.c.period) > now,
        )

    def add(self, new: Appointment) -> None:
        with _business_errors():
            self._connection.execute(insert(appointment).values(self._row(new)))

    def update(self, changed: Appointment) -> None:
        statement = (
            update(appointment)
            .where(
                appointment.c.id == changed.id,
                # Matches only if nobody saved another version meanwhile (NFR-11).
                appointment.c.version == changed.version - 1,
            )
            .values(self._row(changed))
        )
        with _business_errors():
            if self._connection.execute(statement).rowcount != 1:
                raise ConcurrencyConflict

    def _row(self, item: Appointment) -> dict[str, Any]:
        return {
            "id": item.id,
            "customer_id": item.customer_id,
            "professional_id": item.professional_id,
            "service_id": item.service_id,
            "period": Range(item.period.start, item.period.end, bounds="[)"),
            "status": item.status.value,
            "starts_at_local": item.period.start.astimezone(self._zone).replace(tzinfo=None),
            "timezone": self._zone.key,
            "version": item.version,
            "idempotency_key": item.idempotency_key,
            "created_at": item.created_at,
            "cancelled_at": item.cancelled_at,
        }

    def _find(self, *conditions: Any) -> tuple[Appointment, ...]:
        query = select(appointment).where(*conditions).order_by(func.lower(appointment.c.period))
        return tuple(
            Appointment(
                id=AppointmentId(row.id),
                customer_id=CustomerId(row.customer_id),
                professional_id=ProfessionalId(row.professional_id),
                service_id=ServiceId(row.service_id),
                period=TimeSlot(row.period.lower.astimezone(UTC), row.period.upper.astimezone(UTC)),
                idempotency_key=row.idempotency_key,
                created_at=row.created_at,
                status=AppointmentStatus(row.status),
                cancelled_at=row.cancelled_at,
                version=row.version,
            )
            for row in self._connection.execute(query)
        )
