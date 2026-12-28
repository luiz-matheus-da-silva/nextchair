"""Saving, showing and erasing what is known about the user (FR-41 to FR-44)."""

from typing import Any

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextwatch.agent.graph.state import ConversationState, Session
from nextwatch.agent.nodes.context import App
from nextwatch.agent.replies import (
    ALREADY_KNOWN,
    CONFIRM_ERASE,
    ERASE_OPTIONS,
    ERASED,
    KEPT,
    NOTHING_KNOWN,
    STARTERS,
    UNDONE,
    label,
    noted,
    taste_summary,
)
from nextwatch.agent.schemas.turn import Command, Option
from nextwatch.agent.schemas.understanding import Intent
from nextwatch.domain.value_objects.verdict import Verdict

UNDO = Option("Undo", Command.UNDO)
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
        text = noted(news, self._app.library) if undo else ALREADY_KNOWN
        return {
            "asking": "",
            "undo": undo,
            "options": (UNDO, *STARTERS) if undo else STARTERS,
            "messages": [AIMessage(text)],
        }


class Undo:
    def __init__(self, app: App) -> None:
        self._app = app

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        if change := state.get("undo"):
            self._app.memory.change_taste(runtime.context.user_id, change)
        return {"undo": None, "options": STARTERS, "messages": [AIMessage(UNDONE)]}


class ShowTaste:
    def __init__(self, app: App) -> None:
        self._app = app

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        user_id = runtime.context.user_id
        lines = []
        if summary := taste_summary(self._app.memory.taste(user_id), self._app.library):
            lines.append(summary)
        ratings = self._app.memory.ratings(user_id)
        reviews = self._app.memory.reviews(user_id)
        for verdict, heading in (
            (Verdict.LIKED, "Liked"),
            (Verdict.DISLIKED, "Not for you"),
            (Verdict.SEEN, "Seen"),
        ):
            names = [
                label(t) + (f" {reviews[i].stars}★" if i in reviews else "")
                for i, v in ratings.items()
                if v is verdict and (t := self._app.library.get(i))
            ]
            if names:
                lines.append(f"{heading}: {', '.join(sorted(names)[:MAX_SHOWN_RATINGS])}")
        text = "\n".join(["This is what I have about you:", *lines]) if lines else NOTHING_KNOWN
        return {"asking": "", "options": STARTERS, "messages": [AIMessage(text)]}


class Erase:
    def __init__(self, app: App) -> None:
        self._app = app

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        request = state["request"]
        assert request, "routed here by a request"
        if request.command is Command.ERASE_YES:
            self._app.memory.erase(runtime.context.user_id)
            # The conversation itself is deleted after the turn (conversation.py).
            return {"erased": True, "options": STARTERS, "messages": [AIMessage(ERASED)]}
        if request.command is Command.ERASE_NO:
            return {"asking": "", "options": STARTERS, "messages": [AIMessage(KEPT)]}
        # Nothing is erased before an explicit "yes" (rule 4).
        return {
            "asking": "erase",
            "options": ERASE_OPTIONS,
            "messages": [AIMessage(CONFIRM_ERASE)],
        }
