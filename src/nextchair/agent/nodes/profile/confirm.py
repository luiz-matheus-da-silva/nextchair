"""Asks before saving anything about the customer (FR-46)."""

from typing import Any, Literal

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command, interrupt

from nextchair.agent.graph.state import ConversationState
from nextchair.agent.nodes.context import Shop
from nextchair.agent.phrases import NO, YES, normalized
from nextchair.agent.replies import ANSWER_YES_OR_NO, NOT_CHANGED

Next = Literal["commit_profile", "confirm", "understand", "__end__"]


class ConfirmProfile:
    def __init__(self, shop: Shop) -> None:
        self._shop = shop

    def __call__(self, state: ConversationState) -> Command[Next]:
        change = state.get("change")
        assert change, "update_profile guarantees it"
        question = self._shop.replies().confirm_change(change)
        shown = question
        if question == state.get("last_question"):
            shown = f"{ANSWER_YES_OR_NO} {question}"

        # This node restarts from the top on resume, so nothing above may write.
        answer = str(interrupt(shown))
        messages: list[Any] = [AIMessage(shown), HumanMessage(answer)]
        update: dict[str, Any] = {"messages": messages, "last_question": question}

        if normalized(answer) in YES:
            return Command(goto="commit_profile", update=update)
        if normalized(answer) in NO:
            messages.append(AIMessage(NOT_CHANGED))
            update |= {"change": None, "last_question": None}
            # A booking that was waiting for its own "yes" is asked about again.
            waiting = state.get("ready") and state.get("proposal")
            return Command(goto="confirm" if waiting else "__end__", update=update)
        return Command(goto="understand", update=update)
