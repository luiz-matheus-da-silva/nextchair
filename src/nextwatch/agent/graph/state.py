"""Data carried between nodes. The user ID is not here: see design.md, section 3."""

from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, NotRequired, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

from nextwatch.agent.schemas.turn import Option, Request
from nextwatch.domain.entities.taste import TasteChange
from nextwatch.domain.value_objects.ids import TitleId, UserId
from nextwatch.domain.value_objects.language import Language
from nextwatch.domain.value_objects.wishes import Wishes


class ConversationState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    request: NotRequired[Request | None]
    # What may be answered with now (FR-11), and the question behind it.
    options: NotRequired[tuple[Option, ...]]
    asking: NotRequired[str]
    # The numbered list on screen, and everything recommended so far (FR-21, FR-23).
    listed: NotRequired[tuple[TitleId, ...]]
    shown: NotRequired[tuple[TitleId, ...]]
    # The title being talked about, for "I liked it".
    focus: NotRequired[TitleId | None]
    wishes: NotRequired[Wishes]
    # How to take back the last thing saved.
    undo: NotRequired[TasteChange | None]
    last_turn_at: NotRequired[datetime]
    # What the messages removed from a long conversation said (FR-46).
    summary: NotRequired[str]
    # The language of this turn's reply (FR-82).
    language: NotRequired[Language]
    # What this turn lists, as (title ID, reason), for channels that can draw cards (FR-73).
    cards: NotRequired[tuple[tuple[TitleId, str], ...]]
    # Set when the user erased their memory, so that the stored history goes too.
    erased: NotRequired[bool]


def language_of(state: ConversationState) -> Language:
    return state.get("language", Language.EN)


@dataclass(frozen=True, slots=True, kw_only=True)
class Session:
    """Set by the channel, outside anything the model can change (FR-01)."""

    user_id: UserId
