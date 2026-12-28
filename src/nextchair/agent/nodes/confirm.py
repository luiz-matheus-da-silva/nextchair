"""Waits for the customer's answer. Code, not the model, decides what counts as "yes"."""

import re
from typing import Any, Literal
from zoneinfo import ZoneInfo

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command, interrupt

from nextchair.agent.graph.state import ConversationState
from nextchair.agent.replies import NOT_BOOKED, Replies
from nextchair.services.use_cases.availability import Availability

YES = {"yes", "y", "yes please", "yeah", "yep", "confirm", "yes book it", "yes confirm"}
NO = {"no", "n", "no thanks", "nope", "no thank you"}


def _normalized(text: str) -> str:
    return " ".join(re.sub(r"[^a-z ]", " ", text.casefold()).split())


class Confirm:
    def __init__(self, availability: Availability, zone: ZoneInfo) -> None:
        self._availability = availability
        self._zone = zone

    def __call__(
        self, state: ConversationState
    ) -> Command[Literal["commit", "understand", "__end__"]]:
        draft, proposal = state.get("draft"), state.get("proposal")
        assert draft and proposal, "find_slots guarantees these"
        replies = Replies(self._availability.catalog(), self._zone)
        question = replies.confirmation(proposal.offer, draft.service_id)

        # This node restarts from the top on resume, so nothing above may write (AC-02).
        answer = str(interrupt(question))
        messages: list[Any] = [AIMessage(question), HumanMessage(answer)]

        if _normalized(answer) in YES:
            return Command(goto="commit", update={"messages": messages})
        if _normalized(answer) in NO:
            messages.append(AIMessage(NOT_BOOKED))
            return Command(goto="__end__", update={"messages": messages, "proposal": None})
        # Anything else may change a detail, so it is read as a new message (FR-15).
        return Command(goto="understand", update={"messages": messages, "proposal": None})
