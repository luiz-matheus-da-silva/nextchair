from datetime import UTC, date, datetime, time, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

from nextchair.domain.entities.appointment import Appointment
from nextchair.domain.entities.catalog import Professional, Service
from nextchair.domain.rules.availability import SlotSearch, TimeWindow, find_slots, shop_today
from nextchair.domain.value_objects.ids import AppointmentId, CustomerId, ProfessionalId, ServiceId
from nextchair.domain.value_objects.money import Money
from nextchair.domain.value_objects.schedule import Weekday, WorkingHours
from nextchair.domain.value_objects.time_slot import TimeSlot

ZONE = ZoneInfo("America/Sao_Paulo")
FRIDAY = date(2027, 1, 8)
# Thursday 23:30 in the shop is already Friday in UTC.
NOW = datetime(2027, 1, 7, 23, 30, tzinfo=ZONE).astimezone(UTC)

HAIRCUT = Service(ServiceId(uuid4()), "Haircut", 30, Money(4500, "BRL"))
SAM = Professional(ProfessionalId(uuid4()), "Sam", frozenset({HAIRCUT.id}))
ALEX = Professional(ProfessionalId(uuid4()), "Alex", frozenset({HAIRCUT.id}))


def hours(who: Professional, start: str, end: str, day: Weekday = Weekday.FRIDAY) -> WorkingHours:
    return WorkingHours(who.id, day, time.fromisoformat(start), time.fromisoformat(end))


def booked(who: Professional, start: str, minutes: int = 30) -> Appointment:
    begin = datetime.combine(FRIDAY, time.fromisoformat(start), ZONE)
    return Appointment(
        id=AppointmentId(uuid4()),
        customer_id=CustomerId(uuid4()),
        professional_id=who.id,
        service_id=HAIRCUT.id,
        period=TimeSlot(begin, begin + timedelta(minutes=minutes)),
        idempotency_key=str(uuid4()),
        created_at=NOW,
    )


def search(
    working_hours: list[WorkingHours],
    *,
    professionals: tuple[Professional, ...] = (SAM,),
    appointments: tuple[Appointment, ...] = (),
    day: date = FRIDAY,
    now: datetime = NOW,
    window: TimeWindow | None = None,
    professional_id: ProfessionalId | None = None,
    service: Service = HAIRCUT,
    zone: ZoneInfo = ZONE,
) -> SlotSearch:
    return find_slots(
        service=service,
        professionals=professionals,
        working_hours=working_hours,
        appointments=appointments,
        day=day,
        now=now,
        zone=zone,
        window=window,
        professional_id=professional_id,
    )


def starts(result: SlotSearch, zone: ZoneInfo = ZONE) -> list[str]:
    return [offer.period.start.astimezone(zone).strftime("%d %H:%M") for offer in result.offers]


def test_tomorrow_late_at_night_is_the_shop_friday() -> None:
    """AC-04."""
    assert shop_today(NOW, ZONE) + timedelta(days=1) == FRIDAY


def test_offers_at_most_three_slots_every_15_minutes() -> None:
    result = search([hours(SAM, "09:00", "12:00")])

    assert result.exact
    assert starts(result) == ["08 09:00", "08 09:15", "08 09:30"]


def test_service_must_fit_before_the_break() -> None:
    result = search([hours(SAM, "11:30", "12:00"), hours(SAM, "13:00", "13:45")])

    assert starts(result) == ["08 11:30", "08 13:00", "08 13:15"]


def test_booked_time_is_not_offered_but_adjacent_time_is() -> None:
    result = search([hours(SAM, "09:00", "10:30")], appointments=(booked(SAM, "09:30"),))

    assert starts(result) == ["08 09:00", "08 10:00"]


def test_cancelled_appointment_frees_its_time() -> None:
    cancelled = booked(SAM, "09:00").cancel(at=NOW)

    result = search([hours(SAM, "09:00", "09:30")], appointments=(cancelled,))

    assert starts(result) == ["08 09:00"]


def test_past_times_are_not_offered() -> None:
    now = datetime(2027, 1, 8, 9, 20, tzinfo=ZONE)

    result = search([hours(SAM, "09:00", "10:30")], now=now)

    assert starts(result) == ["08 09:30", "08 09:45", "08 10:00"]


def test_window_limits_the_start_time() -> None:
    window = TimeWindow(time(14), time(14, 30))

    result = search([hours(SAM, "09:00", "18:00")], window=window)

    assert starts(result) == ["08 14:00", "08 14:15"]


def test_only_professionals_who_perform_the_service() -> None:
    barber_without_skill = Professional(ProfessionalId(uuid4()), "Kim")

    result = search(
        [hours(barber_without_skill, "09:00", "10:00")], professionals=(barber_without_skill,)
    )

    assert result.offers == ()


def test_inactive_service_has_no_slots() -> None:
    retired = Service(HAIRCUT.id, "Haircut", 30, HAIRCUT.price, active=False)

    assert search([hours(SAM, "09:00", "10:00")], service=retired).offers == ()


def test_any_professional_gets_the_earliest_free_one() -> None:
    result = search(
        [hours(SAM, "09:00", "09:30"), hours(ALEX, "09:00", "09:45")], professionals=(SAM, ALEX)
    )

    # Both are free at 09:00: one offer per time, chosen by name.
    assert starts(result) == ["08 09:00", "08 09:15"]
    assert result.offers[0].professional_id == ALEX.id


def test_requested_professional_is_the_only_one_offered() -> None:
    result = search(
        [hours(SAM, "10:00", "10:30"), hours(ALEX, "09:00", "09:30")],
        professionals=(SAM, ALEX),
        professional_id=SAM.id,
    )

    assert starts(result) == ["08 10:00"]


def test_closest_alternatives_on_the_same_day_come_first() -> None:
    window = TimeWindow(time(15), time(16))

    result = search([hours(SAM, "09:00", "11:00")], window=window)

    assert not result.exact
    assert starts(result) == ["08 10:00", "08 10:15", "08 10:30"]


def test_alternatives_move_to_another_day() -> None:
    result = search([hours(SAM, "09:00", "09:30", Weekday.SATURDAY)])

    assert not result.exact
    assert starts(result) == ["09 09:00", "16 09:00"]


def test_time_skipped_by_daylight_saving_is_not_offered() -> None:
    # Clocks in New York jump from 02:00 to 03:00 on this Sunday.
    zone = ZoneInfo("America/New_York")
    spring_forward = date(2027, 3, 14)

    result = search(
        [hours(SAM, "01:45", "03:30", Weekday.SUNDAY)],
        day=spring_forward,
        now=datetime(2027, 3, 13, 12, tzinfo=zone),
        zone=zone,
    )

    assert starts(result, zone) == ["14 01:45", "14 03:00"]


def test_an_earlier_day_can_be_the_closest_alternative() -> None:
    result = search([hours(SAM, "09:00", "09:30", Weekday.SATURDAY)], day=date(2027, 1, 10))

    assert starts(result)[0] == "09 09:00"
