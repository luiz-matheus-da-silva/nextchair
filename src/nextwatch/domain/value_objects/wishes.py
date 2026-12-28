"""What the user wants now. It is never saved as taste (FR-42)."""

from dataclasses import dataclass

from nextwatch.domain.entities.title import Kind
from nextwatch.domain.value_objects.ids import PersonId, TitleId


@dataclass(frozen=True, slots=True)
class Wishes:
    kind: Kind | None = None
    genres: frozenset[str] = frozenset()
    not_genres: frozenset[str] = frozenset()
    year_from: int | None = None
    year_to: int | None = None
    people: frozenset[PersonId] = frozenset()
    like_title: TitleId | None = None
    original_language: str | None = None
    # Service keys (FR-97) and subjects (FR-98).
    services: frozenset[str] = frozenset()
    topics: frozenset[str] = frozenset()
    # The user's own words, for the model that chooses. Code does not interpret them.
    mood: str | None = None
    # The sentence that asked for a subject or mood, compared by meaning (FR-105).
    words: str | None = None

    def __post_init__(self) -> None:
        for name in ("genres", "not_genres", "people", "services", "topics"):
            object.__setattr__(self, name, frozenset(getattr(self, name)))

    @property
    def is_empty(self) -> bool:
        return self == Wishes()

    def merged(self, newer: "Wishes") -> "Wishes":
        """A follow-up adds to the request: "newer" wins where it says something."""
        return Wishes(
            kind=newer.kind or self.kind,
            genres=newer.genres or self.genres - newer.not_genres,
            not_genres=(self.not_genres - newer.genres) | newer.not_genres,
            year_from=newer.year_from or self.year_from,
            year_to=newer.year_to or self.year_to,
            people=newer.people or self.people,
            like_title=newer.like_title or self.like_title,
            original_language=newer.original_language or self.original_language,
            services=newer.services or self.services,
            topics=newer.topics or self.topics,
            mood=newer.mood or self.mood,
            words=newer.words or self.words,
        )
