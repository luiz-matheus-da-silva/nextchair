"""Reads a TOML seed file into domain objects, which validate it."""

import tomllib
from datetime import time
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

from pydantic import BaseModel, ConfigDict, Field

from nextchair.domain.entities.catalog import Professional, Service
from nextchair.domain.errors import ValidationFailed
from nextchair.domain.value_objects.ids import ProfessionalId, ServiceId
from nextchair.domain.value_objects.money import Money
from nextchair.domain.value_objects.schedule import Weekday, WorkingHours
from nextchair.services.ports.catalog import Catalog


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class _Service(_Strict):
    name: str = Field(min_length=1, max_length=80)
    duration_minutes: int = Field(gt=0, le=480)
    price_cents: int = Field(ge=0)
    active: bool = True


class _Period(_Strict):
    days: list[str]
    from_: str = Field(alias="from")
    to: str


class _Professional(_Strict):
    name: str = Field(min_length=1, max_length=80)
    services: list[str]
    hours: list[_Period] = []
    active: bool = True


class _Shop(_Strict):
    currency: str
    services: list[_Service]
    professionals: list[_Professional]


def _stable_id(kind: str, name: str) -> UUID:
    # The same name gives the same ID, so seeding again updates instead of duplicating.
    return uuid5(NAMESPACE_URL, f"nextchair:{kind}:{name}")


def read_catalog(path: Path) -> Catalog:
    shop = _Shop.model_validate(tomllib.loads(path.read_text(encoding="utf-8")))

    services = {
        item.name: Service(
            id=ServiceId(_stable_id("service", item.name)),
            name=item.name,
            duration_minutes=item.duration_minutes,
            price=Money(item.price_cents, shop.currency),
            active=item.active,
        )
        for item in shop.services
    }

    professionals: list[Professional] = []
    working_hours: list[WorkingHours] = []
    for person in shop.professionals:
        unknown = set(person.services) - services.keys()
        if unknown:
            raise ValidationFailed(f"{person.name} has unknown services: {sorted(unknown)}")
        professional = Professional(
            id=ProfessionalId(_stable_id("professional", person.name)),
            name=person.name,
            service_ids=frozenset(services[name].id for name in person.services),
            active=person.active,
        )
        professionals.append(professional)
        working_hours.extend(
            WorkingHours(
                professional.id,
                Weekday[day.upper()],
                time.fromisoformat(period.from_),
                time.fromisoformat(period.to),
            )
            for period in person.hours
            for day in period.days
        )

    return Catalog(tuple(services.values()), tuple(professionals), tuple(working_hours))
