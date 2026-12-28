from collections.abc import Mapping, Sequence
from typing import Protocol

from nextwatch.domain.entities.public_review import PublicReview
from nextwatch.domain.entities.title import Title
from nextwatch.domain.value_objects.ids import TitleId
from nextwatch.services.ports.artwork import Art


class CatalogRepository(Protocol):
    def load(self) -> Sequence[Title]:
        """Every title, with its genres and credits."""
        ...

    def save(self, titles: Sequence[Title]) -> None:
        """Add or update titles. Nothing is removed, because ratings point at them."""
        ...

    def save_art(self, art: Mapping[TitleId, Art]) -> None: ...

    def public_reviews(self, title_id: TitleId, limit: int) -> Sequence[PublicReview]: ...
