"""The only node that writes the profile."""

from dataclasses import replace
from typing import Any

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextchair.agent.graph.state import ConversationState, Session
from nextchair.agent.nodes.context import Shop
from nextchair.agent.replies import PROFILE_OUTDATED, SAVED
from nextchair.agent.schemas.booking import Action
from nextchair.services.errors import ConcurrencyConflict


class CommitProfile:
    def __init__(self, shop: Shop) -> None:
        self._shop = shop

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        change = state.get("change")
        assert change, "confirm_profile guarantees it"
        done: dict[str, Any] = {"change": None, "last_question": None}
        try:
            self._shop.profiles.change(
                runtime.context.customer_id,
                change,
                expected_version=state.get("change_version", 0),
            )
        except ConcurrencyConflict:
            return done | {"messages": [AIMessage(PROFILE_OUTDATED)]}
        done["messages"] = [AIMessage(SAVED)]

        # A time proposed with someone the customer now avoids is searched again.
        draft, proposal = state.get("draft"), state.get("proposal")
        unwanted = change.avoided_professional_id
        booking = bool(draft and draft.action is Action.BOOK)
        if draft and booking and proposal and proposal.offer.professional_id == unwanted:
            done["draft"] = replace(draft, professional_id=None)
            done["proposal"] = None
        return done
