"""One database transaction shared by the repositories."""

from types import TracebackType
from typing import Self

from sqlalchemy import Engine

from nextwatch.data.repositories.catalog import SqlCatalogRepository
from nextwatch.data.repositories.memory import SqlMemoryRepository
from nextwatch.services.ports.catalog import CatalogRepository
from nextwatch.services.ports.memory import MemoryRepository


class SqlUnitOfWork:
    catalog: CatalogRepository
    memory: MemoryRepository

    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def __enter__(self) -> Self:
        self._connection = self._engine.connect()
        self._transaction = self._connection.begin()
        self.catalog = SqlCatalogRepository(self._connection)
        self.memory = SqlMemoryRepository(self._connection)
        return self

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        # Closing rolls back whatever was not committed.
        self._connection.close()

    def commit(self) -> None:
        self._transaction.commit()
