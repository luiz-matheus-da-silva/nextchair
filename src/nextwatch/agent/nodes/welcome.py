"""Greetings, other subjects and unclear messages all end with a next step (FR-13, FR-14)."""

from typing import Any

from langchain_core.messages import AIMessage

from nextwatch.agent.graph.state import ConversationState, language_of
from nextwatch.agent.replies import starters
from nextwatch.agent.schemas.understanding import Intent
from nextwatch.agent.texts import text

OPENINGS = {Intent.OFF_TOPIC: "off_topic", Intent.UNCLEAR: "unclear"}


class Welcome:
    def __call__(self, state: ConversationState) -> dict[str, Any]:
        request = state["request"]
        assert request, "routed here by a request"
        language = language_of(state)
        opening = text(OPENINGS.get(request.intent, "hello"), language)
        separator = "\n" if request.intent in OPENINGS else " "
        reply = f"{opening}{separator}{text('welcome', language)}"
        return {"asking": "", "options": starters(language), "messages": [AIMessage(reply)]}
