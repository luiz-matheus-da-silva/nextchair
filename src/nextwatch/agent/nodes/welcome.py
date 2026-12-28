"""Greetings, other subjects and unclear messages all end with a next step (FR-13, FR-14)."""

from typing import Any

from langchain_core.messages import AIMessage

from nextwatch.agent.graph.state import ConversationState
from nextwatch.agent.replies import OFF_TOPIC, STARTERS, UNCLEAR, WELCOME
from nextwatch.agent.schemas.understanding import Intent

OPENINGS = {Intent.OFF_TOPIC: OFF_TOPIC, Intent.UNCLEAR: UNCLEAR}


class Welcome:
    def __call__(self, state: ConversationState) -> dict[str, Any]:
        request = state["request"]
        assert request, "routed here by a request"
        opening = OPENINGS.get(request.intent)
        text = f"{opening}\n{WELCOME}" if opening else f"Hello! {WELCOME}"
        return {"asking": "", "options": STARTERS, "messages": [AIMessage(text)]}
