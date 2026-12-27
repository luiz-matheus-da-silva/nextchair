"""One transaction. Nothing is saved unless commit is called."""

from collections.abc import Callable
from types import TracebackType
from typing import Protocol, Self

from nextchair.services.ports.appointments import AppointmentRepository
from nextchair.services.ports.catalog import CatalogReader


class UnitOfWork(Protocol):
    appointments: AppointmentRepository
    catalog: CatalogReader

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...


UnitOfWorkFactory = Callable[[], UnitOfWork]
