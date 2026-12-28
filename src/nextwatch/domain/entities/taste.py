"""What a user likes, kept across conversations (FR-41)."""

from dataclasses import dataclass, replace

from nextwatch.domain.entities.title import Kind
from nextwatch.domain.value_objects.ids import PersonId

MAX_NOTE = 200


@dataclass(frozen=True, slots=True)
class TasteChange:
    """A change the user asked for, not yet applied."""

    like_genres: frozenset[str] = frozenset()
    avoid_genres: frozenset[str] = frozenset()
    like_people: frozenset[PersonId] = frozenset()
    kind: Kind | None = None
    note: str | None = None
    forget_genres: frozenset[str] = frozenset()
    forget_people: frozenset[PersonId] = frozenset()
    forget_kind: bool = False
    forget_note: bool = False

    def __post_init__(self) -> None:
        # A checkpoint gives sets back as lists.
        for name in (
            "like_genres",
            "avoid_genres",
            "like_people",
            "forget_genres",
            "forget_people",
        ):
            object.__setattr__(self, name, frozenset(getattr(self, name)))


@dataclass(frozen=True, slots=True)
class Taste:
    kind_preference: Kind | None = None
    liked_genres: frozenset[str] = frozenset()
    avoided_genres: frozenset[str] = frozenset()
    liked_people: frozenset[PersonId] = frozenset()
    note: str | None = None

    @property
    def is_empty(self) -> bool:
        return self == Taste()

    def apply(self, change: TasteChange) -> "Taste":
        """The latest statement wins: a genre is never both liked and avoided."""
        liked = (self.liked_genres - change.avoid_genres - change.forget_genres) | (
            change.like_genres
        )
        avoided = (self.avoided_genres - change.like_genres - change.forget_genres) | (
            change.avoid_genres
        )
        note = None if change.forget_note else self.note
        kind = None if change.forget_kind else self.kind_preference
        return replace(
            self,
            liked_genres=liked,
            avoided_genres=avoided - change.like_genres,
            liked_people=(self.liked_people - change.forget_people) | change.like_people,
            note=change.note[:MAX_NOTE] if change.note else note,
            kind_preference=change.kind or kind,
        )

    def news_in(self, change: TasteChange) -> TasteChange:
        """Only the parts of a change that are not already true."""
        note = change.note if change.note != self.note else None
        return TasteChange(
            like_genres=change.like_genres - self.liked_genres,
            avoid_genres=change.avoid_genres - self.avoided_genres,
            like_people=change.like_people - self.liked_people,
            kind=change.kind if change.kind != self.kind_preference else None,
            note=note,
            forget_genres=change.forget_genres & (self.liked_genres | self.avoided_genres),
            forget_people=change.forget_people & self.liked_people,
            forget_kind=change.forget_kind and self.kind_preference is not None,
            forget_note=change.forget_note and self.note is not None,
        )

    def undo_of(self, change: TasteChange) -> TasteChange:
        """The change that returns from self.apply(change) to self."""
        after = self.apply(change)
        kind_changed = after.kind_preference != self.kind_preference
        note_changed = after.note != self.note
        return TasteChange(
            like_genres=self.liked_genres - after.liked_genres,
            avoid_genres=self.avoided_genres - after.avoided_genres,
            like_people=self.liked_people - after.liked_people,
            kind=self.kind_preference if kind_changed else None,
            note=self.note if note_changed else None,
            forget_genres=(after.liked_genres - self.liked_genres)
            | (after.avoided_genres - self.avoided_genres),
            forget_people=after.liked_people - self.liked_people,
            forget_kind=kind_changed and self.kind_preference is None,
            forget_note=note_changed and self.note is None,
        )
