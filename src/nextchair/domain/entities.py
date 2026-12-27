"""Business entities. They are immutable: a change returns a new object."""

from dataclasses import dataclass, replace
from datetime import datetime, time
from enum import IntEnum, StrEnum

from nextchair.domain.errors import InvalidTransition, ValidationFailed
from nextchair.domain.ids import AppointmentId, CustomerId, ProfessionalId, ServiceId
from nextchair.domain.values import Money, TimeSlot, require_aware


class Weekday(IntEnum):
    # Same numbers as date.weekday().
    MONDAY = 0
    TUESDAY = 1
    WEDNESDAY = 2
    THURSDAY = 3
    FRIDAY = 4
    SATURDAY = 5
    SUNDAY = 6


class TimeOfDay(StrEnum):
    MORNING = "morning"
    AFTERNOON = "afternoon"
    EVENING = "evening"


class AppointmentStatus(StrEnum):
    BOOKED = "booked"
    CANCELLED = "cancelled"


def _require_text(value: str, field: str) -> None:
    if not value.strip():
        raise ValidationFailed(f"{field} cannot be blank")


@dataclass(frozen=True, slots=True, kw_only=True)
class Customer:
    id: CustomerId
    created_at: datetime
    # None means "not asked yet": the name is required only for the first booking (FR-02).
    name: str | None = None

    def __post_init__(self) -> None:
        require_aware(self.created_at)
        if self.name is not None:
            _require_text(self.name, "name")


@dataclass(frozen=True, slots=True, kw_only=True)
class CustomerProfile:
    """Long-term preferences (FR-41). None or empty means the customer has not said."""

    customer_id: CustomerId
    updated_at: datetime
    usual_service_id: ServiceId | None = None
    preferred_professional_id: ProfessionalId | None = None
    preferred_days: frozenset[Weekday] = frozenset()
    preferred_time: TimeOfDay | None = None
    notes: str | None = None

    def __post_init__(self) -> None:
        require_aware(self.updated_at)


@dataclass(frozen=True, slots=True)
class Service:
    id: ServiceId
    name: str
    duration_minutes: int
    price: Money
    active: bool = True

    def __post_init__(self) -> None:
        _require_text(self.name, "name")
        if self.duration_minutes <= 0:
            raise ValidationFailed("a duration must be positive")


@dataclass(frozen=True, slots=True)
class Professional:
    id: ProfessionalId
    name: str
    # Only these services may be offered with this professional (FR-24).
    service_ids: frozenset[ServiceId] = frozenset()
    active: bool = True

    def __post_init__(self) -> None:
        _require_text(self.name, "name")


@dataclass(frozen=True, slots=True)
class WorkingHours:
    """One weekly period in the shop's local time. A break is the gap between two periods."""

    professional_id: ProfessionalId
    weekday: Weekday
    starts_at: time
    ends_at: time

    def __post_init__(self) -> None:
        if self.ends_at <= self.starts_at:
            raise ValidationFailed("a working period must end after it starts")


@dataclass(frozen=True, slots=True, kw_only=True)
class Appointment:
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
        _require_text(self.idempotency_key, "idempotency_key")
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

    def reschedule(self, period: TimeSlot) -> "Appointment":
        """Move to another slot (FR-32). Availability is checked by the use case."""
        self._require_booked()
        return replace(self, period=period, version=self.version + 1)

    def _require_booked(self) -> None:
        if self.status is not AppointmentStatus.BOOKED:
            raise InvalidTransition("a cancelled appointment cannot change")
