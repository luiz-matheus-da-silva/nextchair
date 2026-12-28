from collections.abc import Sequence
from typing import Protocol

from nextwatch.domain.entities.title import Title


class CatalogRepository(Protocol):
    def load(self) -> Sequence[Title]:
        """Every title, with its genres and credits."""
        ...

    def save(self, titles: Sequence[Title]) -> None:
        """Add or update titles. Nothing is removed, because ratings point at them."""
        ...
