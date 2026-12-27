"""PostgreSQL adapter for the catalogue port."""

from typing import Any

from sqlalchemy import Connection, Engine, Table, delete, insert
from sqlalchemy.dialects.postgresql import insert as upsert_into

from nextchair.data.tables import professional, professional_service, service, working_hours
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
