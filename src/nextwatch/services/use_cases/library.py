"""The catalogue, loaded once, and title and person names resolved against it."""

import re
import unicodedata
from collections.abc import Sequence

from nextwatch.domain.entities.title import Title
from nextwatch.domain.rules.similar import Similarity
from nextwatch.domain.value_objects.ids import PersonId, TitleId
from nextwatch.services.ports.unit_of_work import UnitOfWorkFactory

MAX_MATCHES = 4


def plain(name: str) -> str:
    """Lower case, no accents or punctuation, no leading "the"."""
    text = unicodedata.normalize("NFKD", name.casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = " ".join(re.sub(r"[^a-z0-9 ]", " ", text).split())
    return text.removeprefix("the ")


class Library:
    def __init__(self, unit_of_work: UnitOfWorkFactory) -> None:
        self._unit_of_work = unit_of_work
        self._titles: tuple[Title, ...] = ()
        self._similarity: Similarity | None = None

    def titles(self) -> Sequence[Title]:
        # The catalogue changes only when it is seeded, so it is read once per process.
        if not self._titles:
            with self._unit_of_work() as uow:
                self._titles = tuple(uow.catalog.load())
        return self._titles

    def similarity(self) -> Similarity:
        # Like the titles themselves, built once per process.
        if not self._similarity:
            self._similarity = Similarity(self.titles())
        return self._similarity

    def get(self, title_id: TitleId) -> Title | None:
        return next((t for t in self.titles() if t.id == title_id), None)

    def genres(self) -> tuple[str, ...]:
        return tuple(sorted({genre for t in self.titles() for genre in t.genres}))

    def find(self, name: str) -> tuple[Title, ...]:
        """Exact name first, otherwise names containing it, best known first (FR-32)."""
        wanted = plain(name)
        if not wanted:
            return ()
        ordered = sorted(self.titles(), key=lambda t: -t.popularity)
        exact = [t for t in ordered if any(plain(n) == wanted for n in t.names)]
        partial = [t for t in ordered if any(f" {wanted} " in f" {plain(n)} " for n in t.names)]
        return tuple((exact or partial)[:MAX_MATCHES])

    def person(self, name: str) -> PersonId | None:
        wanted = plain(name)
        for title in sorted(self.titles(), key=lambda t: -t.popularity):
            for credit in title.credits:
                full = plain(credit.name)
                if wanted and (full == wanted or full.split()[-1] == wanted):
                    return credit.person_id
        return None

    def person_name(self, person_id: PersonId) -> str:
        for title in self.titles():
            for credit in title.credits:
                if credit.person_id == person_id:
                    return credit.name
        return "someone"
