"""A movie or series from the catalogue."""

from dataclasses import dataclass
from enum import StrEnum

from nextwatch.domain.value_objects.ids import PersonId, TitleId


class Kind(StrEnum):
    MOVIE = "movie"
    SERIES = "series"


class Role(StrEnum):
    DIRECTOR = "director"
    ACTOR = "actor"


@dataclass(frozen=True, slots=True)
class Credit:
    person_id: PersonId
    name: str
    role: Role


@dataclass(frozen=True, slots=True, kw_only=True)
class Title:
    id: TitleId
    kind: Kind
    name: str
    year: int
    description: str
    # The number of Wikipedia editions about it: how well known it is.
    popularity: int
    genres: frozenset[str]
    credits: tuple[Credit, ...] = ()
    tmdb_id: int | None = None
    # TMDB's path to the image, filled in after seeding.
    poster: str | None = None

    @property
    def person_ids(self) -> frozenset[PersonId]:
        return frozenset(credit.person_id for credit in self.credits)
