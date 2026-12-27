"""PostgreSQL adapter for the catalogue port."""

from typing import Any

from sqlalchemy import Connection, Engine, Table, delete, insert, select
from sqlalchemy.dialects.postgresql import insert as upsert_into

from nextchair.data.tables import professional, professional_service, service, working_hours
from nextchair.domain.entities.catalog import Professional, Service
from nextchair.domain.value_objects.ids import ProfessionalId, ServiceId
from nextchair.domain.value_objects.money import Money
from nextchair.domain.value_objects.schedule import Weekday, WorkingHours
from nextchair.services.ports.catalog import Catalog


def _upsert(connection: Connection, table: Table, row: dict[str, Any]) -> None:
    statement = upsert_into(table).values(row)
    connection.execute(statement.on_conflict_do_update(index_elements=["id"], set_=row))


class SqlCatalogWriter:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def save(self, catalog: Catalog) -> None:
        with self._engine.begin() as connection:
            for item in catalog.services:
                _upsert(
                    connection,
                    service,
                    {
                        "id": item.id,
                        "name": item.name,
                        "duration_minutes": item.duration_minutes,
                        "price_cents": item.price.cents,
                        "currency": item.price.currency,
                        "active": item.active,
                    },
                )
            for person in catalog.professionals:
                _upsert(
                    connection,
                    professional,
                    {"id": person.id, "name": person.name, "active": person.active},
                )
                # Skills and hours have no history, so the file replaces them.
                for table in (professional_service, working_hours):
                    connection.execute(delete(table).where(table.c.professional_id == person.id))
                for service_id in person.service_ids:
                    connection.execute(
                        insert(professional_service).values(
                            professional_id=person.id, service_id=service_id
                        )
                    )
            for hours in catalog.working_hours:
                connection.execute(
                    insert(working_hours).values(
                        professional_id=hours.professional_id,
                        weekday=int(hours.weekday),
                        starts_at=hours.starts_at,
                        ends_at=hours.ends_at,
                    )
                )


class SqlCatalogReader:
    def __init__(self, connection: Connection) -> None:
        self._connection = connection

    def load(self) -> Catalog:
        query = self._connection.execute
        services = tuple(
            Service(
                ServiceId(row.id),
                row.name,
                row.duration_minutes,
                Money(row.price_cents, row.currency),
                row.active,
            )
            for row in query(select(service))
        )
        skills: dict[ProfessionalId, set[ServiceId]] = {}
        for row in query(select(professional_service)):
            skills.setdefault(row.professional_id, set()).add(row.service_id)
        professionals = tuple(
            Professional(
                ProfessionalId(row.id),
                row.name,
                frozenset(skills.get(row.id, ())),
                row.active,
            )
            for row in query(select(professional))
        )
        hours = tuple(
            WorkingHours(row.professional_id, Weekday(row.weekday), row.starts_at, row.ends_at)
            for row in query(select(working_hours))
        )
        return Catalog(services, professionals, hours)
