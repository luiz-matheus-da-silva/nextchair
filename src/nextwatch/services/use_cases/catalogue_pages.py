"""What the catalogue and "for you" pages show (FR-60 to FR-63)."""

from nextwatch.domain.rules.browse import Filters, Page, browse
from nextwatch.domain.rules.for_you import ForYou, Opinion, for_you
from nextwatch.domain.rules.names import plain
from nextwatch.domain.value_objects.ids import TitleId, UserId
from nextwatch.services.use_cases.library import Library
from nextwatch.services.use_cases.memory import Memory


class CataloguePages:
    def __init__(self, library: Library, memory: Memory) -> None:
        self._library = library
        self._memory = memory

    def search(self, filters: Filters, cursor: str | None, limit: int) -> Page:
        ordered = sorted(self._library.titles(), key=lambda t: (-t.popularity, t.name, t.id))
        searchable = [(" | ".join(plain(n) for n in t.names), t) for t in ordered]
        return browse(searchable, filters, cursor, limit)

    def decades(self) -> tuple[int, ...]:
        return tuple(sorted({t.year // 10 * 10 for t in self._library.titles()}, reverse=True))

    def for_you(self, user_id: UserId) -> ForYou:
        return for_you(self._library.titles(), self._memory.taste(user_id), self.opinions(user_id))

    def opinions(self, user_id: UserId) -> dict[TitleId, Opinion]:
        reviews = self._memory.reviews(user_id)
        return {
            title_id: Opinion(verdict, reviews[title_id].stars if title_id in reviews else None)
            for title_id, verdict in self._memory.ratings(user_id).items()
        }
