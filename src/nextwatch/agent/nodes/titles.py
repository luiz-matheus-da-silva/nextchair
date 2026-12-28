"""Details, ratings and the watchlist: everything about one title."""

from typing import Any

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextwatch.agent.graph.state import ConversationState, Session
from nextwatch.agent.nodes.context import App
from nextwatch.agent.replies import (
    EMPTY_WATCHLIST,
    STARTERS,
    WHICH_TITLE,
    details,
    label,
    line,
    title_options,
)
from nextwatch.agent.schemas.turn import Command, Option, Request
from nextwatch.agent.schemas.understanding import Intent
from nextwatch.domain.entities.title import Title
from nextwatch.domain.value_objects.ids import TitleId, UserId
from nextwatch.domain.value_objects.verdict import Verdict

ASKED = {
    Verdict.LIKED: Command.LIKED,
    Verdict.DISLIKED: Command.DISLIKED,
    Verdict.SEEN: Command.SEEN,
}
RECORDED = {
    Verdict.LIKED: "you liked",
    Verdict.DISLIKED: "not for you:",
    Verdict.SEEN: "you have seen",
}


def _say(text: str, options: tuple[Option, ...] = STARTERS, **update: Any) -> dict[str, Any]:
    return {"asking": "", "options": options, "messages": [AIMessage(text)], **update}


class Titles:
    def __init__(self, app: App) -> None:
        self._app = app

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        user_id = runtime.context.user_id
        request = state["request"]
        assert request, "routed here by a request"
        if request.intent is Intent.WATCHLIST and request.watchlist in (None, "show"):
            return self._watchlist(user_id)
        if request.matches:
            return self._which(request, request.matches)
        if request.unknown_title:
            return _say(f"I don't know a title called {request.unknown_title}.")  # FR-32
        title = self._app.library.get(request.title_id) if request.title_id else None
        if title is None:
            listed = state.get("listed", ())
            return self._which(request, listed) if listed else _say(WHICH_TITLE)

        if request.intent is Intent.RATE and request.verdict:
            if request.stars:
                text = self._review(user_id, title, request.stars, request.review)
            else:
                self._app.memory.rate(user_id, title.id, request.verdict)
                text = f"Recorded: {RECORDED[request.verdict]} {label(title)}."
            similar = Option("More like this", Command.SIMILAR, title.id)
            return _say(text, (similar, *STARTERS), focus=title.id)
        if request.intent is Intent.WATCHLIST:
            if request.watchlist == "add":
                self._app.memory.watch(user_id, title.id)
                text = f"Added {label(title)} to your watchlist."
            else:
                self._app.memory.unwatch(user_id, title.id)
                text = f"Removed {label(title)} from your watchlist."
            return _say(text, focus=title.id)
        listed_already = title.id in self._app.memory.watchlist(user_id)
        return _say(details(title), title_options(title, listed=listed_already), focus=title.id)

    def _review(self, user_id: UserId, title: Title, stars: int, text: str | None) -> str:
        previous = self._app.memory.reviews(user_id).get(title.id)
        # "4 stars" alone changes the stars and keeps what was written before.
        written = text or (previous.text if previous else "")
        review = self._app.reviews.save(user_id, title.id, stars, written)
        lines = [f"Reviewed {label(title)}: {stars} of 5 stars."]
        if review.praised:
            lines.append(f"You praised: {', '.join(review.praised)}.")
        if review.criticised:
            lines.append(f"You criticised: {', '.join(review.criticised)}.")
        return "\n".join(lines)

    def _watchlist(self, user_id: UserId) -> dict[str, Any]:
        ids = self._app.memory.watchlist(user_id)
        titles = [t for i in ids if (t := self._app.library.get(i))]
        if not titles:
            return _say(EMPTY_WATCHLIST, listed=())
        lines = [f"{n}. {line(t)}" for n, t in enumerate(titles, start=1)]
        options = tuple(Option(label(t), Command.DETAILS, t.id) for t in titles[:10])
        return _say(
            "\n".join(["Your watchlist:", *lines]),
            options,
            listed=tuple(t.id for t in titles),
            cards=tuple((t.id, "") for t in titles[:10]),
        )

    def _which(self, request: Request, ids: tuple[TitleId, ...]) -> dict[str, Any]:
        """Each option carries out what was asked, on that title."""
        command = Command.DETAILS
        if request.intent is Intent.RATE and request.verdict:
            command = ASKED[request.verdict]
        elif request.intent is Intent.WATCHLIST:
            command = Command.WATCH_REMOVE if request.watchlist == "remove" else Command.WATCH_ADD
        elif request.intent is Intent.RECOMMEND:
            command = Command.SIMILAR
        titles = [t for i in ids if (t := self._app.library.get(i))]
        return _say(
            WHICH_TITLE,
            tuple(
                Option(label(t), command, t.id, stars=request.stars, review=request.review)
                for t in titles
            ),
        )
