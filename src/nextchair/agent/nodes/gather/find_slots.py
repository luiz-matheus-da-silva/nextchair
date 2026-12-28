"""Plain code, no model: offers times, or proposes the one the customer asked for."""

from datetime import datetime
from typing import Any
from uuid import uuid4

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextchair.agent.graph.state import ConversationState, Session
from nextchair.agent.nodes.context import Shop
from nextchair.agent.replies import ASK_NAME, IN_THE_PAST, NEXT_FREE, Replies
from nextchair.agent.schemas.booking import Action, Draft, Proposal
from nextchair.domain.rules.availability import TIME_OF_DAY, TimeWindow, shop_today
from nextchair.domain.value_objects.ids import CustomerId
from nextchair.domain.value_objects.schedule import Weekday


class FindSlots:
    def __init__(self, shop: Shop) -> None:
        self._shop = shop

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        customer_id = runtime.context.customer_id
        draft = state.get("draft")
        assert draft and draft.service_id, "the earlier nodes guarantee these"
        anytime = state["request"].bare == "any_time" and draft.day is None
        # With no preference, searching from today gives the earliest free times (FR-58).
        day = draft.day or shop_today(self._shop.clock.now(), self._shop.zone)
        window = None
        if draft.at:
            window = TimeWindow(draft.at, draft.at.replace(second=59, microsecond=999999))
        elif draft.time_of_day:
            window = TIME_OF_DAY[draft.time_of_day]
        result = self._shop.availability.search(
            customer_id,
            draft.service_id,
            day,
            professional_id=draft.professional_id,
            window=window,
            moving=draft.appointment_id,
        )

        if draft.at and result.exact:
            proposal = Proposal(result.offers[0], str(uuid4()))
            needs_name = (
                draft.action is Action.BOOK
                and self._shop.customers.register(customer_id).name is None  # FR-02
            )
            if needs_name:
                return {"proposal": proposal, "ready": False, "messages": [AIMessage(ASK_NAME)]}
            return {"proposal": proposal, "ready": True}

        replies = self._shop.replies()
        if anytime:
            intro = NEXT_FREE
        elif result.exact:
            intro = "These times are free:"
        else:
            intro = self._why_not(customer_id, replies, draft)
        text = replies.offers(result.offers, intro)
        return {"offered": result.offers, "ready": False, "messages": [AIMessage(text)]}

    def _why_not(self, customer_id: CustomerId, replies: Replies, draft: Draft) -> str:
        assert draft.day, "checked by the caller"
        now = self._shop.clock.now()
        past = draft.day < shop_today(now, self._shop.zone) or (
            draft.at is not None and datetime.combine(draft.day, draft.at, self._shop.zone) <= now
        )
        if past:
            reason = IN_THE_PAST
        elif not self._works_that_day(customer_id, draft):
            reason = replies.closed(Weekday(draft.day.weekday()), draft.professional_id)
        else:
            reason = "That time is not free." if draft.at else "Nothing is free then."
        return f"{reason} The closest times are:"

    def _works_that_day(self, customer_id: CustomerId, draft: Draft) -> bool:
        assert draft.day, "checked by the caller"
        weekday = draft.day.weekday()
        catalog = self._shop.availability.catalog()
        _, profile = self._shop.profiles.view(customer_id)
        avoided = profile.avoided_professional_ids if profile else frozenset()
        able = {
            p.id
            for p in catalog.professionals
            if p.active
            and draft.service_id in p.service_ids
            and (p.id == draft.professional_id if draft.professional_id else p.id not in avoided)
        }
        return any(
            h.professional_id in able and h.weekday == weekday for h in catalog.working_hours
        )
