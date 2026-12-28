"""Plain code, no model: offers times, or proposes the one the customer asked for."""

from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextchair.agent.graph.state import ConversationState, Session
from nextchair.agent.replies import ASK_NAME, Replies
from nextchair.agent.schemas.booking import Proposal
from nextchair.domain.rules.availability import TIME_OF_DAY, TimeWindow
from nextchair.services.use_cases.availability import Availability
from nextchair.services.use_cases.customers import Customers


class FindSlots:
    def __init__(self, availability: Availability, customers: Customers, zone: ZoneInfo) -> None:
        self._availability = availability
        self._customers = customers
        self._zone = zone

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        draft = state.get("draft")
        assert draft and draft.service_id and draft.day, "collect_details guarantees these"
        window = None
        if draft.at:
            window = TimeWindow(draft.at, draft.at.replace(second=59, microsecond=999999))
        elif draft.time_of_day:
            window = TIME_OF_DAY[draft.time_of_day]
        result = self._availability.search(
            runtime.context.customer_id,
            draft.service_id,
            draft.day,
            professional_id=draft.professional_id,
            window=window,
        )

        if draft.at and result.exact:
            proposal = Proposal(result.offers[0], str(uuid4()))
            if self._customers.register(runtime.context.customer_id).name is None:  # FR-02
                return {"proposal": proposal, "messages": [AIMessage(ASK_NAME)]}
            return {"proposal": proposal}

        replies = Replies(self._availability.catalog(), self._zone)
        text = replies.offers(result.offers, exact=result.exact, asked_time=draft.at is not None)
        return {"offered": result.offers, "messages": [AIMessage(text)]}
