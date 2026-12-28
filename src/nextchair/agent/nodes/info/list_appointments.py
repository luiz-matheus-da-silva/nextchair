"""The customer's own upcoming appointments (FR-31)."""

from typing import Any

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextchair.agent.graph.state import ConversationState, Session
from nextchair.agent.nodes.context import Shop
from nextchair.agent.replies import NO_APPOINTMENTS


class ListAppointments:
    def __init__(self, shop: Shop) -> None:
        self._shop = shop

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        upcoming = self._shop.upcoming(runtime.context.customer_id)
        text = (
            self._shop.replies().appointments(upcoming, "Your appointments:")
            if upcoming
            else NO_APPOINTMENTS
        )
        return {"messages": [AIMessage(text)]}
