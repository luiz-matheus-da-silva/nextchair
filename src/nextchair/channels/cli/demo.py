"""Loads invented customers through the same use cases as the application (FR-54)."""

import tomllib
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Literal
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field

from nextchair.domain.entities.customer import CustomerProfile, TimeOfDay
from nextchair.domain.rules.availability import shop_today
from nextchair.domain.value_objects.ids import CustomerId
from nextchair.domain.value_objects.schedule import Weekday
from nextchair.services.ports.clock import Clock
from nextchair.services.use_cases.availability import Availability
from nextchair.services.use_cases.book import BookAppointment, BookingRequest
from nextchair.services.use_cases.cancel import CancelAppointment
from nextchair.services.use_cases.customers import Customers

DayName = Literal["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


class _Strict(BaseModel):
    # A misspelled key must fail instead of being ignored.
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class DemoProfile(_Strict):
    usual_service: str | None = None
    preferred_professional: str | None = None
    preferred_days: list[DayName] = []
    preferred_time: TimeOfDay | None = None
    notes: str | None = Field(default=None, max_length=500)


class DemoAppointment(_Strict):
    service: str
    professional: str
    weekday: DayName
    time: time
    weeks_ahead: int = Field(default=0, ge=0, le=8)
    cancelled: bool = False


class DemoCustomer(_Strict):
    name: str = Field(min_length=1, max_length=80)
    profile: DemoProfile | None = None
    appointments: list[DemoAppointment] = []


class Demo(_Strict):
    customers: list[DemoCustomer]


def read_demo(path: Path) -> Demo:
    return Demo.model_validate(tomllib.loads(path.read_text(encoding="utf-8")))


def demo_customer_id(name: str) -> CustomerId:
    return CustomerId(uuid5(NAMESPACE_URL, f"nextchair:customer:{name}"))


class DemoLoader:
    def __init__(
        self,
        *,
        customers: Customers,
        availability: Availability,
        book: BookAppointment,
        cancel: CancelAppointment,
        clock: Clock,
        zone: ZoneInfo,
    ) -> None:
        self._customers = customers
        self._availability = availability
        self._book = book
        self._cancel = cancel
        self._clock = clock
        self._zone = zone

    def __call__(self, demo: Demo) -> None:
        catalog = self._availability.catalog()
        services = {s.name: s.id for s in catalog.services}
        professionals = {p.name: p.id for p in catalog.professionals}
        today = shop_today(self._clock.now(), self._zone)

        for person in demo.customers:
            customer_id = demo_customer_id(person.name)
            self._customers.register(customer_id, person.name)
            if profile := person.profile:
                usual, preferred = profile.usual_service, profile.preferred_professional
                self._customers.add_profile(
                    CustomerProfile(
                        customer_id=customer_id,
                        updated_at=self._clock.now(),
                        # An unknown name raises KeyError, which names it.
                        usual_service_id=services[usual] if usual else None,
                        preferred_professional_id=(professionals[preferred] if preferred else None),
                        preferred_days=frozenset(
                            Weekday[day.upper()] for day in profile.preferred_days
                        ),
                        preferred_time=profile.preferred_time,
                        notes=profile.notes,
                    )
                )
            for wanted in person.appointments:
                day = _next(Weekday[wanted.weekday.upper()], today, wanted.weeks_ahead)
                start = datetime.combine(day, wanted.time, self._zone)
                booked = self._book(
                    BookingRequest(
                        customer_id,
                        professionals[wanted.professional],
                        services[wanted.service],
                        start,
                        f"demo:{customer_id}:{start.isoformat()}",
                    )
                )
                if wanted.cancelled:
                    self._cancel(customer_id, booked.id, expected_version=booked.version)


def _next(weekday: Weekday, today: date, weeks_ahead: int) -> date:
    # Never today, so the time cannot have passed or be inside the 2-hour notice.
    ahead = (weekday - today.weekday() - 1) % 7 + 1
    return today + timedelta(days=ahead, weeks=weeks_ahead)
