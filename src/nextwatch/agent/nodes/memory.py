"""Saving, showing and erasing what is known about the user (FR-41 to FR-44)."""

from typing import Any

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextwatch.agent.graph.state import ConversationState, Session, language_of
from nextwatch.agent.nodes.context import App
from nextwatch.agent.replies import erase_options, label, noted, option, starters, taste_summary
from nextwatch.agent.schemas.turn import Command
from nextwatch.agent.schemas.understanding import Intent
from nextwatch.agent.texts import text
from nextwatch.domain.value_objects.verdict import Verdict

# Ratings listed when asked what is known, newest choices being few in number.
MAX_SHOWN_RATINGS = 10


class SaveTaste:
    def __init__(self, app: App) -> None:
        self._app = app

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        request = state["request"]
        assert request and request.change, "routed here by a change"
        user_id = runtime.context.user_id
        news = self._app.memory.taste(user_id).news_in(request.change)
        undo = self._app.memory.change_taste(user_id, news)
        if not undo and request.intent is not Intent.TASTE_CHANGE:
            return {}  # nothing new, and a recommendation follows
        language = language_of(state)
        reply = (
            noted(news, self._app.library, language) if undo else text("already_known", language)
        )
        return {
            "asking": "",
            "undo": undo,
            "options": (option("opt_undo", language, Command.UNDO), *starters(language))
            if undo
            else starters(language),
            "messages": [AIMessage(reply)],
        }


class Undo:
    def __init__(self, app: App) -> None:
        self._app = app

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        if change := state.get("undo"):
            self._app.memory.change_taste(runtime.context.user_id, change)
        language = language_of(state)
        reply = AIMessage(text("undone", language))
        return {"undo": None, "options": starters(language), "messages": [reply]}


class ShowTaste:
    def __init__(self, app: App) -> None:
        self._app = app

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        user_id = runtime.context.user_id
        language = language_of(state)
        lines = []
        taste = self._app.memory.taste(user_id)
        if summary := taste_summary(taste, self._app.library, language):
            lines.append(summary)
        ratings = self._app.memory.ratings(user_id)
        reviews = self._app.memory.reviews(user_id)
        for verdict, heading in (
            (Verdict.LIKED, "liked_heading"),
            (Verdict.DISLIKED, "disliked_heading"),
            (Verdict.SEEN, "seen_heading"),
        ):
            names = [
                label(t, language) + (f" {reviews[i].stars}★" if i in reviews else "")
                for i, v in ratings.items()
                if v is verdict and (t := self._app.library.get(i))
            ]
            if names:
                lines.append(
                    f"{text(heading, language)}: {', '.join(sorted(names)[:MAX_SHOWN_RATINGS])}"
                )
        heading = text("about_you", language)
        reply = "\n".join([heading, *lines]) if lines else text("nothing_known", language)
        return {"asking": "", "options": starters(language), "messages": [AIMessage(reply)]}


class Erase:
    def __init__(self, app: App) -> None:
        self._app = app

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        request = state["request"]
        assert request, "routed here by a request"
        language = language_of(state)
        if request.command is Command.ERASE_YES:
            self._app.memory.erase(runtime.context.user_id)
            # The conversation itself is deleted after the turn (conversation.py).
            done = AIMessage(text("erased", language))
            return {"erased": True, "options": starters(language), "messages": [done]}
        if request.command is Command.ERASE_NO:
            kept = AIMessage(text("kept", language))
            return {"asking": "", "options": starters(language), "messages": [kept]}
        # Nothing is erased before an explicit "yes" (rule 4).
        return {
            "asking": "erase",
            "options": erase_options(language),
            "messages": [AIMessage(text("confirm_erase", language))],
        }
