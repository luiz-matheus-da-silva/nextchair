"""Reads a TOML seed file into domain objects, which validate it."""

import tomllib
from datetime import time
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

from nextchair.domain.entities.catalog import Professional, Service
from nextchair.domain.errors import ValidationFailed
from nextchair.domain.value_objects.ids import ProfessionalId, ServiceId
from nextchair.domain.value_objects.money import Money
from nextchair.domain.value_objects.schedule import Weekday, WorkingHours
from nextchair.services.ports.catalog import Catalog


def _stable_id(kind: str, name: str) -> UUID:
    # The same name gives the same ID, so seeding again updates instead of duplicating.
    return uuid5(NAMESPACE_URL, f"nextchair:{kind}:{name}")


def read_catalog(path: Path) -> Catalog:
    data = tomllib.loads(path.read_text(encoding="utf-8"))

    services = {
        item["name"]: Service(
            id=ServiceId(_stable_id("service", item["name"])),
            name=item["name"],
            duration_minutes=item["duration_minutes"],
            price=Money(item["price_cents"], data["currency"]),
            active=item.get("active", True),
        )
        for item in data["services"]
    }

    professionals: list[Professional] = []
    working_hours: list[WorkingHours] = []
    for item in data["professionals"]:
        unknown = set(item["services"]) - services.keys()
        if unknown:
            raise ValidationFailed(f"{item['name']} has unknown services: {sorted(unknown)}")
        professional = Professional(
            id=ProfessionalId(_stable_id("professional", item["name"])),
            name=item["name"],
            service_ids=frozenset(services[name].id for name in item["services"]),
            active=item.get("active", True),
        )
        professionals.append(professional)
        working_hours.extend(
            WorkingHours(
                professional.id,
                Weekday[day.upper()],
                time.fromisoformat(period["from"]),
                time.fromisoformat(period["to"]),
            )
            for period in item.get("hours", [])
            for day in period["days"]
        )

    return Catalog(tuple(services.values()), tuple(professionals), tuple(working_hours))
