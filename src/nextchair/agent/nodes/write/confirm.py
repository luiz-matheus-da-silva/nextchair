"""Waits for the customer's answer. Code, not the model, decides what counts as "yes"."""

import re
from typing import Any, Literal

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command, interrupt

from nextchair.agent.graph.state import ConversationState
from nextchair.agent.nodes.context import Shop
from nextchair.agent.replies import ANSWER_YES_OR_NO, NOT_BOOKED, NOT_CHANGED
from nextchair.agent.schemas.booking import Action

YES = {"yes", "y", "yes please", "yeah", "yep", "confirm", "yes book it", "yes confirm"}
NO = {"no", "n", "no thanks", "nope", "no thank you"}

Next = Literal["commit_book", "commit_reschedule", "commit_cancel", "understand", "__end__"]
COMMITS: dict[Action, Next] = {
    Action.BOOK: "commit_book",
    Action.RESCHEDULE: "commit_reschedule",
    Action.CANCEL: "commit_cancel",
}


def normalized(text: str) -> str:
    return " ".join(re.sub(r"[^a-z ]", " ", text.casefold()).split())


class Confirm:
    def __init__(self, shop: Shop) -> None:
        self._shop = shop

    def __call__(self, state: ConversationState) -> Command[Next]:
        draft, proposal = state.get("draft"), state.get("proposal")
        assert draft and draft.service_id and proposal, "the earlier nodes guarantee these"
        replies = self._shop.replies()
        if draft.action is Action.CANCEL:
            question = replies.confirm_cancel(proposal.offer, draft.service_id)
        elif draft.action is Action.RESCHEDULE:
            assert draft.current_start, "set when the appointment was selected"
            question = replies.confirm_move(proposal.offer, draft.service_id, draft.current_start)
        else:
            question = replies.confirm_booking(proposal.offer, draft.service_id)
        shown = question
        if question == state.get("last_question"):
            shown = f"{ANSWER_YES_OR_NO} {question}"

        # This node restarts from the top on resume, so nothing above may write (AC-02).
        answer = str(interrupt(shown))
        messages: list[Any] = [AIMessage(shown), HumanMessage(answer)]
        update: dict[str, Any] = {"messages": messages, "last_question": question}

        if normalized(answer) in YES:
            return Command(goto=COMMITS[draft.action], update=update)
        if normalized(answer) in NO:
            booking = draft.action is Action.BOOK
            messages.append(AIMessage(NOT_BOOKED if booking else NOT_CHANGED))
            # A booking draft stays, to change a detail. A change to an appointment ends.
            return Command(
                goto="__end__",
                update=update
                | {
                    "draft": draft if booking else None,
                    "proposal": None,
                    "ready": False,
                    "last_question": None,
                },
            )
        # Anything else may be a change or a question, so it is read as a new message (FR-15).
        return Command(goto="understand", update=update)
