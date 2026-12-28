"""One turn after code has checked it, and the options offered to answer with."""

from dataclasses import dataclass, field
from enum import StrEnum

from nextwatch.agent.schemas.understanding import Intent
from nextwatch.domain.entities.taste import TasteChange
from nextwatch.domain.value_objects.ids import TitleId
from nextwatch.domain.value_objects.verdict import Verdict
from nextwatch.domain.value_objects.wishes import Wishes


class Command(StrEnum):
    """What an option does. Read by code, without a model (FR-12)."""

    RECOMMEND_MOVIE = "recommend_movie"
    RECOMMEND_SERIES = "recommend_series"
    GENRE = "genre"
    SURPRISE = "surprise"
    MORE = "more"
    DETAILS = "details"
    SIMILAR = "similar"
    WATCH_ADD = "watch_add"
    WATCH_REMOVE = "watch_remove"
    WATCHLIST = "watchlist"
    LIKED = "liked"
    DISLIKED = "disliked"
    SEEN = "seen"
    TASTE = "taste"
    UNDO = "undo"
    ERASE_YES = "erase_yes"
    ERASE_NO = "erase_no"


@dataclass(frozen=True, slots=True)
class Option:
    label: str
    command: Command
    # A title ID or a genre, depending on the command.
    value: str | None = None
    # A review waiting to be told which of several titles it is about.
    stars: int | None = None
    review: str | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class Request:
    intent: Intent
    wishes: Wishes = field(default_factory=Wishes)
    title_id: TitleId | None = None
    # Several titles match the name: ask which (FR-32).
    matches: tuple[TitleId, ...] = ()
    unknown_title: str | None = None
    verdict: Verdict | None = None
    stars: int | None = None
    review: str | None = None
    watchlist: str | None = None
    change: TasteChange | None = None
    command: Command | None = None

    def __post_init__(self) -> None:
        # A checkpoint gives tuples back as lists.
        object.__setattr__(self, "matches", tuple(self.matches))
