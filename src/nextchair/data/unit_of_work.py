"""One database transaction shared by the repositories."""

from types import TracebackType
from typing import Self
from zoneinfo import ZoneInfo

from sqlalchemy import Engine

from nextchair.data.repositories.appointments import SqlAppointmentRepository
from nextchair.data.repositories.catalog import SqlCatalogReader
from nextchair.data.repositories.customers import SqlCustomerRepository
from nextchair.services.ports.appointments import AppointmentRepository
from nextchair.services.ports.catalog import CatalogReader
from nextchair.services.ports.customers import CustomerRepository


class SqlUnitOfWork:
    appointments: AppointmentRepository
    catalog: CatalogReader
    customers: CustomerRepository

    def __init__(self, engine: Engine, zone: ZoneInfo) -> None:
        self._engine = engine
        self._zone = zone

    def __enter__(self) -> Self:
        self._connection = self._engine.connect()
        self._transaction = self._connection.begin()
        self.appointments = SqlAppointmentRepository(self._connection, self._zone)
        self.catalog = SqlCatalogReader(self._connection)
        self.customers = SqlCustomerRepository(self._connection)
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
