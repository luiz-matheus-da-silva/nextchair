from dataclasses import FrozenInstanceError, replace
from datetime import UTC, datetime, time, timedelta
from uuid import uuid4

import pytest

from nextchair.domain.entities.appointment import Appointment, AppointmentStatus
from nextchair.domain.entities.catalog import Service
from nextchair.domain.entities.customer import Customer, CustomerProfile
from nextchair.domain.errors import InvalidTransition, ValidationFailed
from nextchair.domain.value_objects.ids import AppointmentId, CustomerId, ProfessionalId, ServiceId
from nextchair.domain.value_objects.money import Money
from nextchair.domain.value_objects.schedule import Weekday, WorkingHours
from nextchair.domain.value_objects.time_slot import TimeSlot

NOON = datetime(2027, 1, 8, 12, 0, tzinfo=UTC)
HALF_HOUR = timedelta(minutes=30)


def slot(start: datetime = NOON) -> TimeSlot:
    return TimeSlot(start, start + HALF_HOUR)


def appointment() -> Appointment:
    return Appointment(
        id=AppointmentId(uuid4()),
        customer_id=CustomerId(uuid4()),
        professional_id=ProfessionalId(uuid4()),
        service_id=ServiceId(uuid4()),
        period=slot(),
        idempotency_key="key-1",
        created_at=NOON - timedelta(days=1),
    )


def test_adjacent_slots_do_not_overlap() -> None:
    assert not slot().overlaps(slot(NOON + HALF_HOUR))


def test_intersecting_slots_overlap() -> None:
    assert slot().overlaps(slot(NOON + timedelta(minutes=15)))


@pytest.mark.parametrize("end", [NOON, NOON - HALF_HOUR])
def test_slot_must_end_after_it_starts(end: datetime) -> None:
    with pytest.raises(ValidationFailed):
        TimeSlot(NOON, end)


def test_slot_rejects_time_without_zone() -> None:
    with pytest.raises(ValidationFailed):
        TimeSlot(NOON.replace(tzinfo=None), NOON)


@pytest.mark.parametrize(("cents", "currency"), [(-1, "BRL"), (100, "reais")])
def test_invalid_money(cents: int, currency: str) -> None:
    with pytest.raises(ValidationFailed):
        Money(cents, currency)


def test_service_needs_a_positive_duration() -> None:
    with pytest.raises(ValidationFailed):
        Service(ServiceId(uuid4()), "Haircut", 0, Money(4500, "BRL"))


def test_new_customer_may_have_no_name_but_never_a_blank_one() -> None:
    assert Customer(id=CustomerId(uuid4()), created_at=NOON).name is None
    with pytest.raises(ValidationFailed):
        Customer(id=CustomerId(uuid4()), created_at=NOON, name="  ")


def test_working_period_must_end_after_it_starts() -> None:
    with pytest.raises(ValidationFailed):
        WorkingHours(ProfessionalId(uuid4()), Weekday.FRIDAY, time(12), time(9))


def test_appointment_is_immutable() -> None:
    with pytest.raises(FrozenInstanceError):
        appointment().version = 9  # type: ignore[misc]


def test_cancel_keeps_the_record_and_raises_the_version() -> None:
    original = appointment()

    cancelled = original.cancel(at=NOON)

    assert cancelled.status is AppointmentStatus.CANCELLED
    assert cancelled.cancelled_at == NOON
    assert (original.version, cancelled.version) == (1, 2)
    assert original.status is AppointmentStatus.BOOKED


def test_reschedule_moves_the_slot_and_raises_the_version() -> None:
    later = slot(NOON + timedelta(days=1))

    moved = appointment().reschedule(later)

    assert (moved.period, moved.version) == (later, 2)


def test_cancelled_appointment_cannot_change() -> None:
    cancelled = appointment().cancel(at=NOON)

    with pytest.raises(InvalidTransition):
        cancelled.cancel(at=NOON)
    with pytest.raises(InvalidTransition):
        cancelled.reschedule(slot())


@pytest.mark.parametrize(
    ("status", "cancelled_at"),
    [(AppointmentStatus.CANCELLED, None), (AppointmentStatus.BOOKED, NOON)],
)
def test_status_and_cancellation_time_must_agree(
    status: AppointmentStatus, cancelled_at: datetime | None
) -> None:
    with pytest.raises(ValidationFailed):
        replace(appointment(), status=status, cancelled_at=cancelled_at)


def test_version_starts_at_one() -> None:
    with pytest.raises(ValidationFailed):
        replace(appointment(), version=0)


def test_profile_version_starts_at_one() -> None:
    profile = CustomerProfile(customer_id=CustomerId(uuid4()), updated_at=NOON)

    assert profile.version == 1
    with pytest.raises(ValidationFailed):
        replace(profile, version=0)


def test_entities_are_equal_when_their_ids_are_equal() -> None:
    original = appointment()

    assert original.cancel(at=NOON) == original
    assert hash(original.cancel(at=NOON)) == hash(original)
    assert appointment() != original
