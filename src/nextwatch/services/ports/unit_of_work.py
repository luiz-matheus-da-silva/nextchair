from collections.abc import Callable
from types import TracebackType
from typing import Protocol, Self

from nextwatch.services.ports.catalog import CatalogRepository
from nextwatch.services.ports.memory import MemoryRepository


class UnitOfWork(Protocol):
    """One transaction. Leaving the block without commit() writes nothing."""

    catalog: CatalogRepository
    memory: MemoryRepository

    def __enter__(self) -> Self: ...

    def __exit__(
        self,
        kind: type[BaseException] | None,
        error: BaseException | None,
        traceback: TracebackType | None,
    ) -> None: ...

    def commit(self) -> None: ...


UnitOfWorkFactory = Callable[[], UnitOfWork]
