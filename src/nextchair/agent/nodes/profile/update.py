"""Shows the profile, or prepares a change for confirmation. Writes nothing."""

from typing import Any

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextchair.agent.graph.state import ConversationState, Session
from nextchair.agent.nodes.context import Shop
from nextchair.agent.replies import ALREADY_SAVED, ASK_WHAT_TO_CHANGE
from nextchair.services.use_cases.profiles import NO_PROFILE


class UpdateProfile:
    def __init__(self, shop: Shop) -> None:
        self._shop = shop

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        customer_id = runtime.context.customer_id
        request = state["request"]
        customer, profile = self._shop.profiles.view(customer_id)

        def say(text: str) -> dict[str, Any]:
            return {"change": None, "messages": [AIMessage(text)]}

        replies = self._shop.replies()
        if request.profile_view:
            return say(replies.profile(customer, profile))
        if request.unknown_names:
            return say(replies.unknown(request.unknown_names))  # AC-08
        change = request.profile_change
        if change is None:
            return say(ASK_WHAT_TO_CHANGE)
        if not self._shop.profiles.differs(customer_id, change):
            return say(ALREADY_SAVED)
        return {"change": change, "change_version": profile.version if profile else NO_PROFILE}
