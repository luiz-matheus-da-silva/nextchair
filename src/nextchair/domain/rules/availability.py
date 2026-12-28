"""Free slot calculation (FR-21). Pure: the current time and all data are arguments."""

from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from nextchair.domain.entities.appointment import Appointment, AppointmentStatus
from nextchair.domain.entities.catalog import Professional, Service
from nextchair.domain.entities.customer import TimeOfDay
from nextchair.domain.errors import ValidationFailed
from nextchair.domain.validation import require_aware
from nextchair.domain.value_objects.ids import ProfessionalId
from nextchair.domain.value_objects.schedule import WorkingHours
from nextchair.domain.value_objects.time_slot import TimeSlot

SLOT_STEP = timedelta(minutes=15)
MAX_OFFERS = 3  # FR-22
SEARCH_DAYS = 14


@dataclass(frozen=True, slots=True)
class TimeWindow:
    """Preferred start times in the shop's local time: earliest <= start < latest."""

    earliest: time
    latest: time

    def __post_init__(self) -> None:
        if self.latest <= self.earliest:
            raise ValidationFailed("a time window must end after it starts")


TIME_OF_DAY = {
    TimeOfDay.MORNING: TimeWindow(time(0), time(12)),
    TimeOfDay.AFTERNOON: TimeWindow(time(12), time(18)),
    TimeOfDay.EVENING: TimeWindow(time(18), time(23, 59, 59)),
}


@dataclass(frozen=True, slots=True)
class Offer:
    professional_id: ProfessionalId
    period: TimeSlot


@dataclass(frozen=True, slots=True)
class SlotSearch:
    offers: tuple[Offer, ...]
    # False when the offers are alternatives, so the reply can say so (FR-23).
    exact: bool


def shop_today(now: datetime, zone: ZoneInfo) -> date:
    """The date in the shop, whatever the server's time zone is (FR-13)."""
    require_aware(now)
    return now.astimezone(zone).date()


def find_slots(
    *,
    service: Service,
    professionals: Iterable[Professional],
    working_hours: Iterable[WorkingHours],
    appointments: Iterable[Appointment],
    day: date,
    now: datetime,
    zone: ZoneInfo,
    professional_id: ProfessionalId | None = None,
    window: TimeWindow | None = None,
    customer_busy: Iterable[TimeSlot] = (),
) -> SlotSearch:
    """Return up to three slots on the requested day, or else the closest alternatives."""
    today = shop_today(now, zone)
    qualified = sorted(
        (
            person
            for person in professionals
            if person.active
            and service.id in person.service_ids  # FR-24
            and (professional_id is None or person.id == professional_id)
        ),
        key=lambda person: person.name,
    )
    if not service.active or not qualified:
        return SlotSearch(offers=(), exact=False)

    hours = tuple(working_hours)
    busy = tuple(a for a in appointments if a.status is AppointmentStatus.BOOKED)
    duration = timedelta(minutes=service.duration_minutes)
    mine = tuple(customer_busy)

    def free_on(on: date) -> list[Offer]:
        # One offer per start time. The first professional by name wins a tie.
        by_start: dict[datetime, Offer] = {}
        for person in qualified:
            taken = [a.period for a in busy if a.professional_id == person.id]
            for period in _candidates(person.id, hours, on, zone, duration):
                if period.start <= now:  # FR-35
                    continue
                # A customer cannot sit in two chairs at once (FR-36).
                if any(period.overlaps(other) for other in (*taken, *mine)):
                    continue
                by_start.setdefault(period.start, Offer(person.id, period))
        return [by_start[start] for start in sorted(by_start)]

    matching = [
        offer
        for offer in free_on(day)
        if window is None
        or window.earliest <= offer.period.start.astimezone(zone).time() < window.latest
    ]
    if matching:
        return SlotSearch(offers=tuple(matching[:MAX_OFFERS]), exact=True)

    # "Closest" means the smallest distance in time from what was asked (FR-23).
    target = datetime.combine(day, window.earliest if window else time.min, zone)
    first = max(today, min(day, today + timedelta(days=SEARCH_DAYS)))
    last = max(day, today) + timedelta(days=SEARCH_DAYS)
    candidates = [
        offer
        for offset in range((last - first).days + 1)
        for offer in free_on(first + timedelta(days=offset))
    ]
    closest = sorted(candidates, key=lambda o: abs(o.period.start - target))[:MAX_OFFERS]
    return SlotSearch(offers=tuple(sorted(closest, key=lambda o: o.period.start)), exact=False)


def _candidates(
    professional_id: ProfessionalId,
    working_hours: tuple[WorkingHours, ...],
    day: date,
    zone: ZoneInfo,
    duration: timedelta,
) -> Iterator[TimeSlot]:
    for period in working_hours:
        if period.professional_id != professional_id or period.weekday != day.weekday():
            continue
        local = datetime.combine(day, period.starts_at)
        closes = datetime.combine(day, period.ends_at, zone).astimezone(UTC)
        while local.time() < period.ends_at and local.date() == day:
            start = local.replace(tzinfo=zone).astimezone(UTC)
            # A local time skipped by daylight saving does not survive the round trip.
            exists = start.astimezone(zone).replace(tzinfo=None) == local
            # Durations are added in UTC, so a clock change cannot stretch them.
            if exists and start + duration <= closes:
                yield TimeSlot(start, start + duration)
            local += SLOT_STEP
