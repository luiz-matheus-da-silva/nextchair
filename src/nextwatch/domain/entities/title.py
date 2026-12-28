"""A movie or series from the catalogue."""

from dataclasses import dataclass
from enum import StrEnum

from nextwatch.domain.entities.offer import Offer, Way
from nextwatch.domain.rules.services import service_key
from nextwatch.domain.value_objects.ids import PersonId, TitleId
from nextwatch.domain.value_objects.language import Language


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
    # The address of their photo, when the image source has one (FR-91).
    photo: str | None = None


@dataclass(frozen=True, slots=True)
class Synopsis:
    """A summary and the page it came from, which its licence asks us to name."""

    language: Language
    text: str
    url: str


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
    tvdb_id: int | None = None
    # Addresses of the images, filled in after seeding.
    poster: str | None = None
    backdrop: str | None = None
    # Empty where Wikidata has nothing in that language; English is shown then (FR-84).
    name_es: str | None = None
    name_pt: str | None = None
    description_es: str | None = None
    description_pt: str | None = None
    synopses: tuple[Synopsis, ...] = ()
    # The source's audience score out of 10, and how many voted (FR-92).
    score: float | None = None
    votes: int = 0
    # The language it was made in, as two letters (FR-93).
    original_language: str | None = None
    # What it is about, in the source's English words (FR-98).
    keywords: frozenset[str] = frozenset()
    offers: tuple[Offer, ...] = ()

    def name_in(self, language: Language) -> str:
        return {Language.ES: self.name_es, Language.PT: self.name_pt}.get(language) or self.name

    def description_in(self, language: Language) -> str:
        found = {Language.ES: self.description_es, Language.PT: self.description_pt}.get(language)
        return found or self.description

    def synopsis_in(self, language: Language) -> Synopsis | None:
        """In that language, else in English (FR-84)."""
        found = {s.language: s for s in self.synopses}
        return found.get(language) or found.get(Language.EN)

    @property
    def services(self) -> frozenset[str]:
        """The services that include it, without paying for this title."""
        return frozenset(service_key(o.service) for o in self.offers if o.way is Way.STREAM)

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(n for n in (self.name, self.name_es, self.name_pt) if n)

    @property
    def person_ids(self) -> frozenset[PersonId]:
        return frozenset(credit.person_id for credit in self.credits)
