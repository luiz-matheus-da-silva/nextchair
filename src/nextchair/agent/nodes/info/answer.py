"""Answers from stored data only (FR-20). No model call."""

from typing import Any

from langchain_core.messages import AIMessage

from nextchair.agent.graph.state import ConversationState
from nextchair.agent.nodes.context import Shop
from nextchair.agent.replies import ASK_DAY, NO_INFORMATION
from nextchair.agent.schemas.booking import Action


class Answer:
    def __init__(self, shop: Shop) -> None:
        self._shop = shop

    def __call__(self, state: ConversationState) -> dict[str, Any]:
        request = state["request"]
        replies = self._shop.replies()
        if request.unknown_names:
            text = replies.unknown(request.unknown_names)  # AC-08
        elif request.topic in ("services", "prices", "durations"):
            text = replies.price_list(request.service_id)
        elif request.topic == "professionals":
            text = replies.team(request.service_id)
        elif request.topic == "hours":
            text = replies.hours(request.professional_id)
        else:
            text = NO_INFORMATION  # FR-55
        text = text or NO_INFORMATION

        # A question does not abandon what was being arranged.
        draft = state.get("draft")
        if draft and draft.action is Action.BOOK and draft.service_id and draft.day is None:
            text = f"{text}\n{ASK_DAY}"
        return {"messages": [AIMessage(text)]}
