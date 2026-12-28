"""Details, ratings and the watchlist: everything about one title."""

from typing import Any

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextwatch.agent.graph.state import ConversationState, Session, language_of
from nextwatch.agent.nodes.context import App
from nextwatch.agent.replies import details, label, line, option, starters, title_options
from nextwatch.agent.schemas.turn import Command, Option, Request
from nextwatch.agent.schemas.understanding import Intent
from nextwatch.agent.texts import text
from nextwatch.domain.entities.title import Title
from nextwatch.domain.value_objects.ids import TitleId, UserId
from nextwatch.domain.value_objects.language import Language
from nextwatch.domain.value_objects.verdict import Verdict

ASKED = {
    Verdict.LIKED: Command.LIKED,
    Verdict.DISLIKED: Command.DISLIKED,
    Verdict.SEEN: Command.SEEN,
}


def _say(
    reply: str, language: Language, options: tuple[Option, ...] = (), **update: Any
) -> dict[str, Any]:
    return {
        "asking": "",
        "options": options or starters(language),
        "messages": [AIMessage(reply)],
        **update,
    }


class Titles:
    def __init__(self, app: App) -> None:
        self._app = app

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        user_id = runtime.context.user_id
        request = state["request"]
        assert request, "routed here by a request"
        language = language_of(state)
        if request.intent is Intent.WATCHLIST and request.watchlist in (None, "show"):
            return self._watchlist(user_id, language)
        if request.matches:
            return self._which(request, request.matches, language)
        if request.unknown_title:
            unknown = text("unknown_title", language, name=request.unknown_title)
            return _say(unknown, language)  # FR-32
        title = self._app.library.get(request.title_id) if request.title_id else None
        if title is None:
            listed = state.get("listed", ())
            if listed:
                return self._which(request, listed, language)
            return _say(text("which_title", language), language)

        if request.intent is Intent.RATE and request.verdict:
            if request.stars:
                reply = self._review(user_id, title, request.stars, request.review, language)
            else:
                self._app.memory.rate(user_id, title.id, request.verdict)
                reply = text(f"rated_{request.verdict}", language, title=label(title, language))
            similar = option("opt_similar", language, Command.SIMILAR, title.id)
            return _say(reply, language, (similar, *starters(language)), focus=title.id)
        if request.intent is Intent.WATCHLIST:
            if request.watchlist == "add":
                self._app.memory.watch(user_id, title.id)
                reply = text("added", language, title=label(title, language))
            else:
                self._app.memory.unwatch(user_id, title.id)
                reply = text("removed", language, title=label(title, language))
            return _say(reply, language, focus=title.id)
        listed_already = title.id in self._app.memory.watchlist(user_id)
        options = title_options(title, language, listed=listed_already)
        return _say(details(title, language), language, options, focus=title.id)

    def _review(
        self,
        user_id: UserId,
        title: Title,
        stars: int,
        said: str | None,
        language: Language,
    ) -> str:
        previous = self._app.memory.reviews(user_id).get(title.id)
        # "4 stars" alone changes the stars and keeps what was written before.
        written = said or (previous.text if previous else "")
        review = self._app.reviews.save(user_id, title.id, stars, written, language)
        lines = [text("reviewed", language, title=label(title, language), stars=stars)]
        if review.praised:
            lines.append(text("you_praised", language, what=", ".join(review.praised)))
        if review.criticised:
            lines.append(text("you_criticised", language, what=", ".join(review.criticised)))
        return "\n".join(lines)

    def _watchlist(self, user_id: UserId, language: Language) -> dict[str, Any]:
        ids = self._app.memory.watchlist(user_id)
        titles = [t for i in ids if (t := self._app.library.get(i))]
        if not titles:
            return _say(text("empty_watchlist", language), language, listed=())
        lines = [f"{n}. {line(t, language)}" for n, t in enumerate(titles, start=1)]
        options = tuple(Option(label(t, language), Command.DETAILS, t.id) for t in titles[:10])
        return _say(
            "\n".join([text("your_watchlist", language), *lines]),
            language,
            options,
            listed=tuple(t.id for t in titles),
            cards=tuple((t.id, "") for t in titles[:10]),
        )

    def _which(
        self, request: Request, ids: tuple[TitleId, ...], language: Language
    ) -> dict[str, Any]:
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
            text("which_title", language),
            language,
            tuple(
                Option(
                    label(t, language), command, t.id, stars=request.stars, review=request.review
                )
                for t in titles
            ),
        )
