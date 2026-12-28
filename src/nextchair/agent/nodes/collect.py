"""Merges the new message into the booking draft and asks only for what is missing (FR-12)."""

from dataclasses import replace
from typing import Any
from zoneinfo import ZoneInfo

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextchair.agent.graph.state import ConversationState, Session
from nextchair.agent.replies import ASK_DAY, Replies
from nextchair.agent.schemas.booking import Draft
from nextchair.agent.schemas.understanding import CustomerRequest
from nextchair.domain.rules.availability import Offer
from nextchair.services.use_cases.availability import Availability
from nextchair.services.use_cases.customers import Customers


class CollectDetails:
    def __init__(self, availability: Availability, customers: Customers, zone: ZoneInfo) -> None:
        self._availability = availability
        self._customers = customers
        self._zone = zone

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        request = state["request"]
        self._customers.register(runtime.context.customer_id, request.customer_name)

        draft = self._merge(state.get("draft") or Draft(), request, state.get("offered", ()))
        replies = Replies(self._availability.catalog(), self._zone)
        question = None
        if request.unknown_names:
            question = replies.unknown(request.unknown_names)  # AC-08
        elif draft.service_id is None:
            question = replies.ask_service()
        elif draft.day is None:
            question = ASK_DAY

        update: dict[str, Any] = {"draft": draft, "offered": (), "proposal": None}
        if question:
            update["messages"] = [AIMessage(question)]
        return update

    def _merge(self, draft: Draft, request: CustomerRequest, offered: tuple[Offer, ...]) -> Draft:
        picked = self._picked(request, offered)
        if picked:
            local = picked.period.start.astimezone(self._zone)
            return replace(
                draft,
                day=local.date(),
                at=local.time(),
                time_of_day=None,
                professional_id=picked.professional_id,
            )
        # A new value replaces only its own field, so one detail can change (FR-15).
        at, time_of_day = draft.at, draft.time_of_day
        if request.at:
            at, time_of_day = request.at, None
        elif request.time_of_day:
            at, time_of_day = None, request.time_of_day
        return Draft(
            service_id=request.service_id or draft.service_id,
            professional_id=request.professional_id or draft.professional_id,
            day=request.day or draft.day,
            at=at,
            time_of_day=time_of_day,
        )

    def _picked(self, request: CustomerRequest, offered: tuple[Offer, ...]) -> Offer | None:
        if request.choice and request.choice <= len(offered):
            return offered[request.choice - 1]
        if request.at and request.day is None:
            for offer in offered:
                if offer.period.start.astimezone(self._zone).time() == request.at:
                    return offer
        return None
