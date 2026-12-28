from collections.abc import Collection, Mapping, Sequence
from datetime import timedelta
from typing import Protocol

from nextwatch.domain.entities.public_review import PublicReview
from nextwatch.domain.entities.title import Title
from nextwatch.domain.value_objects.ids import TitleId
from nextwatch.domain.value_objects.language import Language
from nextwatch.services.ports.artwork import Art


class CatalogRepository(Protocol):
    def load(self) -> Sequence[Title]:
        """Every title, with its genres and credits."""
        ...

    def save(self, titles: Sequence[Title]) -> None:
        """Add or update titles. Nothing is removed, because ratings point at them."""
        ...

    def save_art(self, art: Mapping[TitleId, Art]) -> None: ...

    def translation(self, text_hash: str, language: Language) -> str | None: ...

    def save_translation(self, text_hash: str, language: Language, translated: str) -> None: ...

    def older_than(self, age: timedelta) -> Collection[TitleId]:
        """The titles whose answer from the source was kept longer ago than that."""
        ...

    def public_reviews(self, title_id: TitleId, limit: int) -> Sequence[PublicReview]: ...
