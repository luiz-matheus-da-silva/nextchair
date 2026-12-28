"""What the catalogue and "for you" pages show (FR-60 to FR-63, FR-99)."""

from collections import Counter
from functools import cached_property
from random import Random

from nextwatch.domain.entities.offer import Way
from nextwatch.domain.entities.title import Title
from nextwatch.domain.rules.because import Because, because_rows
from nextwatch.domain.rules.browse import Filters, Page, browse
from nextwatch.domain.rules.for_you import ForYou, Opinion, for_you
from nextwatch.domain.rules.names import plain
from nextwatch.domain.rules.services import service_key
from nextwatch.domain.value_objects.ids import TitleId, UserId
from nextwatch.services.use_cases.library import Library
from nextwatch.services.use_cases.memory import Memory

# Enough to cover what people subscribe to, without a list nobody reads.
SERVICES_LISTED = 15
# A language with fewer titles than this is not worth a line in the list.
TITLES_FOR_LANGUAGE = 5


class CataloguePages:
    def __init__(self, library: Library, memory: Memory, chance: Random | None = None) -> None:
        self._chance = chance or Random()
        self._library = library
        self._memory = memory

    def search(self, filters: Filters, cursor: str | None, limit: int) -> Page:
        return browse(self._searchable, filters, cursor, limit)

    # The catalogue changes only when it is seeded, so what is derived from it is made once.
    @cached_property
    def _searchable(self) -> tuple[tuple[str, Title], ...]:
        ordered = sorted(self._library.titles(), key=lambda t: (-t.popularity, t.name, t.id))
        return tuple((" | ".join(plain(n) for n in t.names), t) for t in ordered)

    @cached_property
    def decades(self) -> tuple[int, ...]:
        return tuple(sorted({t.year // 10 * 10 for t in self._library.titles()}, reverse=True))

    @cached_property
    def services(self) -> tuple[tuple[str, str], ...]:
        """Key and name of the services that include most titles."""
        counts: Counter[str] = Counter()
        names: dict[str, str] = {}
        for title in self._library.titles():
            counts.update(title.services)
            for offer in title.offers:
                if offer.way is Way.STREAM:
                    key = service_key(offer.service)
                    # The shortest name is the service's own, not a plan's or a reseller's.
                    names[key] = min(names.get(key, offer.service), offer.service, key=len)
        return tuple((key, names[key]) for key, _ in counts.most_common(SERVICES_LISTED))

    @cached_property
    def languages(self) -> tuple[str, ...]:
        counts = Counter(t.original_language for t in self._library.titles())
        return tuple(code for code, n in counts.most_common() if code and n >= TITLES_FOR_LANGUAGE)

    def for_you(self, user_id: UserId) -> ForYou:
        return for_you(
            self._library.titles(),
            self._memory.taste(user_id),
            self.opinions(user_id),
            self._chance,
        )

    def because(self, user_id: UserId) -> tuple[Because, ...]:
        opinions = self.opinions(user_id)
        rated = {
            title: opinion.stars
            for title_id, opinion in opinions.items()
            if opinion.stars and (title := self._library.get(title_id))
        }
        avoided = self._memory.taste(user_id).avoided_genres
        unwanted = set(opinions) | {t.id for t in self._library.titles() if t.genres & avoided}
        return because_rows(rated, self._library.similarity(), unwanted, self._chance)

    def opinions(self, user_id: UserId) -> dict[TitleId, Opinion]:
        reviews = self._memory.reviews(user_id)
        return {
            title_id: Opinion(verdict, reviews[title_id].stars if title_id in reviews else None)
            for title_id, verdict in self._memory.ratings(user_id).items()
        }
