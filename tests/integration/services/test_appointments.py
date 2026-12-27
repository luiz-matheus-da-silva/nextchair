from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, time
from pathlib import Path
from threading import Barrier
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from sqlalchemy import Engine, text

from fakes import FixedClock
from nextchair.channels.cli.seed_file import read_catalog
from nextchair.data.repositories.appointments import SqlAppointmentRepository
from nextchair.data.repositories.catalog import SqlCatalogWriter
from nextchair.data.unit_of_work import SqlUnitOfWork
from nextchair.domain.entities.appointment import Appointment, AppointmentStatus
from nextchair.domain.value_objects.ids import CustomerId
from nextchair.services.errors import (
    AppointmentLimitReached,
    AppointmentNotFound,
    ConcurrencyConflict,
    CustomerAlreadyBooked,
    IdempotencyKeyReused,
    PastBooking,
    SlotTaken,
    SlotUnavailable,
    TooLateToChange,
)
from nextchair.services.use_cases.book import BookAppointment, BookingRequest
from nextchair.services.use_cases.cancel import CancelAppointment
from nextchair.services.use_cases.list_upcoming import ListUpcomingAppointments
from nextchair.services.use_cases.reschedule import RescheduleAppointment, RescheduleRequest

ZONE = ZoneInfo("America/Sao_Paulo")
FRIDAY = date(2027, 1, 8)
NOW = datetime(2027, 1, 7, 10, 0, tzinfo=ZONE).astimezone(UTC)
CATALOG = read_catalog(Path(__file__).parents[3] / "seed" / "shop.toml")
HAIRCUT = CATALOG.services[0]
SAM, ALEX = CATALOG.professionals


def at(clock_time: str, day: date = FRIDAY) -> datetime:
    return datetime.combine(day, time.fromisoformat(clock_time), ZONE).astimezone(UTC)


class Shop:
    def __init__(self, engine: Engine, now: datetime = NOW) -> None:
        self.engine = engine
        clock = FixedClock(now)

        def unit_of_work() -> SqlUnitOfWork:
            return SqlUnitOfWork(engine, ZONE)

        self.book = BookAppointment(unit_of_work, clock, ZONE)
        self.reschedule = RescheduleAppointment(unit_of_work, clock, ZONE)
        self.cancel = CancelAppointment(unit_of_work, clock)
        self.upcoming = ListUpcomingAppointments(unit_of_work, clock)

    def customer(self) -> CustomerId:
        customer = CustomerId(uuid4())
        with self.engine.begin() as connection:
            connection.execute(
                text("INSERT INTO customer (id, created_at) VALUES (:id, now())"), {"id": customer}
            )
        return customer

    def booking(self, customer: CustomerId, clock_time: str, key: str | None = None) -> Appointment:
        return self.book(request(customer, clock_time, key))


def request(customer: CustomerId, clock_time: str, key: str | None = None) -> BookingRequest:
    return BookingRequest(customer, SAM.id, HAIRCUT.id, at(clock_time), key or str(uuid4()))


@pytest.fixture
def shop(engine: Engine) -> Shop:
    SqlCatalogWriter(engine).save(CATALOG)
    return Shop(engine)


def test_booking_is_listed(shop: Shop) -> None:
    ana = shop.customer()

    booked = shop.booking(ana, "09:00")

    [listed] = shop.upcoming(ana)
    assert (listed.id, listed.period) == (booked.id, booked.period)


def test_only_own_appointments_are_visible(shop: Shop) -> None:
    ana, bia = shop.customer(), shop.customer()
    booked = shop.booking(ana, "09:00")

    assert shop.upcoming(bia) == ()
    with pytest.raises(AppointmentNotFound):
        shop.cancel(bia, booked.id, expected_version=1)


def test_taken_slot_offers_alternatives(shop: Shop) -> None:
    shop.booking(shop.customer(), "09:00")

    with pytest.raises(SlotUnavailable) as error:
        shop.booking(shop.customer(), "09:00")

    assert [o.period.start for o in error.value.alternatives] == [
        at("09:30"),
        at("09:45"),
        at("10:00"),
    ]


def test_two_confirmations_at_the_same_moment_book_once(shop: Shop) -> None:
    """AC-01."""
    for clock_time in ("09:00", "10:00", "11:00", "14:00", "15:00"):
        requests = [request(shop.customer(), clock_time) for _ in range(2)]
        start_together = Barrier(2)

        def attempt(
            booking: BookingRequest, gate: Barrier = start_together
        ) -> Appointment | SlotUnavailable:
            gate.wait()
            try:
                return shop.book(booking)
            except SlotUnavailable as error:
                return error

        with ThreadPoolExecutor(2) as pool:
            results = list(pool.map(attempt, requests))

        [refused] = [r for r in results if isinstance(r, SlotUnavailable)]
        assert refused.alternatives
        assert sum(isinstance(r, Appointment) for r in results) == 1


def test_repeated_confirmation_books_once(shop: Shop) -> None:
    """NFR-04."""
    ana = shop.customer()

    first = shop.booking(ana, "09:00", key="confirm-1")
    second = shop.booking(ana, "09:00", key="confirm-1")

    assert first.id == second.id
    assert len(shop.upcoming(ana)) == 1


def test_key_cannot_be_reused_for_another_booking(shop: Shop) -> None:
    ana = shop.customer()
    shop.booking(ana, "09:00", key="confirm-1")

    with pytest.raises(IdempotencyKeyReused):
        shop.booking(ana, "10:00", key="confirm-1")
    with pytest.raises(IdempotencyKeyReused):
        shop.booking(shop.customer(), "09:00", key="confirm-1")


def test_past_time_is_rejected(shop: Shop) -> None:
    with pytest.raises(PastBooking):
        shop.book(
            BookingRequest(
                shop.customer(), SAM.id, HAIRCUT.id, at("09:00", date(2027, 1, 6)), "key"
            )
        )


def test_fourth_appointment_is_rejected(shop: Shop) -> None:
    """FR-36."""
    ana = shop.customer()
    for clock_time in ("09:00", "10:00", "11:00"):
        shop.booking(ana, clock_time)

    with pytest.raises(AppointmentLimitReached):
        shop.booking(ana, "14:00")


def test_customer_appointments_never_overlap(shop: Shop) -> None:
    ana = shop.customer()
    shop.booking(ana, "13:00")

    with pytest.raises(CustomerAlreadyBooked):
        shop.book(BookingRequest(ana, ALEX.id, HAIRCUT.id, at("13:00"), "other"))


def test_cancel_keeps_the_record_and_can_be_repeated(shop: Shop) -> None:
    ana = shop.customer()
    booked = shop.booking(ana, "09:00")

    first = shop.cancel(ana, booked.id, expected_version=1)
    second = shop.cancel(ana, booked.id, expected_version=1)

    assert first.status is second.status is AppointmentStatus.CANCELLED
    assert second.version == 2
    assert shop.upcoming(ana) == ()


def test_change_less_than_two_hours_before_is_blocked(shop: Shop) -> None:
    """FR-34."""
    ana = shop.customer()
    booked = shop.booking(ana, "09:00")
    late = Shop(shop.engine, now=at("07:01"))

    with pytest.raises(TooLateToChange):
        late.cancel(ana, booked.id, expected_version=1)
    with pytest.raises(TooLateToChange):
        late.reschedule(RescheduleRequest(ana, booked.id, at("15:00"), expected_version=1))


def test_reschedule_moves_the_appointment(shop: Shop) -> None:
    ana = shop.customer()
    booked = shop.booking(ana, "09:00")
    change = RescheduleRequest(ana, booked.id, at("09:15"), expected_version=1)

    moved = shop.reschedule(change)
    repeated = shop.reschedule(change)

    [listed] = shop.upcoming(ana)
    assert listed.period == moved.period == repeated.period
    assert (moved.period.start, listed.version) == (at("09:15"), 2)


def test_failed_reschedule_keeps_the_original(shop: Shop) -> None:
    """AC-05."""
    ana = shop.customer()
    booked = shop.booking(ana, "09:00")
    shop.booking(shop.customer(), "10:00")

    with pytest.raises(SlotUnavailable):
        shop.reschedule(RescheduleRequest(ana, booked.id, at("10:00"), expected_version=1))

    [listed] = shop.upcoming(ana)
    assert (listed.period, listed.version) == (booked.period, 1)


def test_outdated_change_is_rejected(shop: Shop) -> None:
    """NFR-11."""
    ana = shop.customer()
    booked = shop.booking(ana, "09:00")
    shop.reschedule(RescheduleRequest(ana, booked.id, at("10:00"), expected_version=1))

    with pytest.raises(ConcurrencyConflict):
        shop.cancel(ana, booked.id, expected_version=1)
    with pytest.raises(ConcurrencyConflict):
        shop.reschedule(RescheduleRequest(ana, booked.id, at("11:00"), expected_version=1))


def lose_first_write(monkeypatch: pytest.MonkeyPatch, method: str) -> None:
    """Simulate a deadlock: the database rejects one write although the slot stays free."""
    original = getattr(SqlAppointmentRepository, method)
    failures = [SlotTaken()]

    def flaky(repository: SqlAppointmentRepository, item: Appointment) -> None:
        if failures:
            raise failures.pop()
        original(repository, item)

    monkeypatch.setattr(SqlAppointmentRepository, method, flaky)


def test_booking_is_retried_when_the_slot_is_still_free(
    shop: Shop, monkeypatch: pytest.MonkeyPatch
) -> None:
    ana = shop.customer()
    lose_first_write(monkeypatch, "add")

    booked = shop.booking(ana, "09:00")

    assert shop.upcoming(ana) == (booked,)


def test_reschedule_never_reports_failure_after_saving(
    shop: Shop, monkeypatch: pytest.MonkeyPatch
) -> None:
    ana = shop.customer()
    booked = shop.booking(ana, "09:00")
    lose_first_write(monkeypatch, "update")

    moved = shop.reschedule(RescheduleRequest(ana, booked.id, at("10:00"), expected_version=1))

    assert (moved.period.start, moved.version) == (at("10:00"), 2)
