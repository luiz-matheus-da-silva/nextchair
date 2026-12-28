"""Answers to what we offered, read by code (FR-12). Anything else goes to the model."""

from typing import Any

from nextwatch.agent.graph.state import ConversationState
from nextwatch.agent.phrases import NO, YES, normalized
from nextwatch.agent.replies import starters
from nextwatch.agent.schemas.turn import Command, Option, Request
from nextwatch.agent.schemas.understanding import Intent
from nextwatch.domain.entities.title import Kind
from nextwatch.domain.value_objects.ids import TitleId
from nextwatch.domain.value_objects.language import Language
from nextwatch.domain.value_objects.verdict import Verdict
from nextwatch.domain.value_objects.wishes import Wishes

VERDICTS = {
    Command.LIKED: Verdict.LIKED,
    Command.DISLIKED: Verdict.DISLIKED,
    Command.SEEN: Verdict.SEEN,
}
WATCHLIST = {Command.WATCHLIST: "show", Command.WATCH_ADD: "add", Command.WATCH_REMOVE: "remove"}


class ReadShortcut:
    def __call__(self, state: ConversationState) -> dict[str, Any]:
        text = normalized(state["messages"][-1].text)
        option = self._matching(text, state)
        # Every turn starts here, so the cards of the last one are cleared.
        return {"request": self._request(option) if option else None, "cards": ()}

    def _matching(self, text: str, state: ConversationState) -> Option | None:
        if state.get("asking") == "erase":
            if text in YES:
                return Option("", Command.ERASE_YES)
            if text in NO:
                return Option("", Command.ERASE_NO)
        listed = state.get("listed", ())
        if text.isdigit() and 0 < int(text) <= len(listed):
            return Option("", Command.DETAILS, listed[int(text) - 1])
        # The starting options work at any time, even before anything was said.
        every_language = [o for language in Language for o in starters(language)]
        offered = (*state.get("options", ()), *every_language)
        return next((o for o in offered if normalized(o.label) == text), None)

    def _request(self, option: Option) -> Request:
        command, value = option.command, option.value
        title_id = TitleId(value) if value and command is not Command.GENRE else None
        if command in VERDICTS:
            return Request(
                intent=Intent.RATE,
                title_id=title_id,
                verdict=VERDICTS[command],
                stars=option.stars,
                review=option.review,
            )
        if command in WATCHLIST:
            return Request(intent=Intent.WATCHLIST, title_id=title_id, watchlist=WATCHLIST[command])
        intent, wishes = Intent.RECOMMEND, Wishes()
        if command is Command.RECOMMEND_MOVIE:
            wishes = Wishes(kind=Kind.MOVIE)
        elif command is Command.RECOMMEND_SERIES:
            wishes = Wishes(kind=Kind.SERIES)
        elif command is Command.GENRE and value:
            wishes = Wishes(genres=frozenset({value}))
        elif command is Command.SIMILAR:
            wishes = Wishes(like_title=title_id)
        elif command is Command.MORE:
            intent = Intent.MORE
        elif command is Command.DETAILS:
            intent = Intent.TITLE_INFO
        elif command is Command.TASTE:
            intent = Intent.TASTE_SHOW
        elif command in (Command.ERASE_YES, Command.ERASE_NO):
            intent = Intent.ERASE
        return Request(intent=intent, wishes=wishes, title_id=title_id, command=command)
