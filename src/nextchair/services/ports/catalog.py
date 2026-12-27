"""The shop's catalogue and the port that stores it (FR-52)."""

from dataclasses import dataclass
from typing import Protocol

from nextchair.domain.entities.catalog import Professional, Service
from nextchair.domain.value_objects.schedule import WorkingHours


@dataclass(frozen=True, slots=True)
class Catalog:
    services: tuple[Service, ...]
    professionals: tuple[Professional, ...]
    working_hours: tuple[WorkingHours, ...]


class CatalogWriter(Protocol):
    def save(self, catalog: Catalog) -> None:
        """Insert or update everything in one transaction. Safe to repeat."""
        ...


class CatalogReader(Protocol):
    def load(self) -> Catalog: ...
