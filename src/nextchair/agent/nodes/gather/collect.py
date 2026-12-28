"""Merges the new message into the draft and asks only for what is missing (FR-12)."""

from dataclasses import replace
from typing import Any

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextchair.agent.graph.state import ConversationState, Session
from nextchair.agent.nodes.context import Shop
from nextchair.agent.replies import (
    ANY_HINT,
    ASK_DAY,
    ASK_NEW_TIME,
    DID_NOT_UNDERSTAND,
    EXAMPLES,
    NO_USUAL,
    SHOP_NOT_READY,
    Replies,
)
from nextchair.agent.schemas.booking import Action, Draft
from nextchair.agent.schemas.understanding import CustomerRequest
from nextchair.domain.rules.availability import Offer
from nextchair.domain.value_objects.ids import CustomerId
from nextchair.services.ports.catalog import Catalog
from nextchair.services.use_cases.book import MAX_UPCOMING


class CollectDetails:
    def __init__(self, shop: Shop) -> None:
        self._shop = shop

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        customer_id = runtime.context.customer_id
        request = state["request"]
        self._shop.customers.register(customer_id, request.customer_name)
        catalog = self._shop.availability.catalog()
        replies = Replies(catalog, self._shop.zone)
        draft = self._merge(state.get("draft") or Draft(), request, state.get("offered", ()))
        update: dict[str, Any] = {"offered": (), "proposal": None, "ready": False}

        def ask(question: str, keep: Draft | None) -> dict[str, Any]:
            # Saying the same thing twice does not help: add what could be said (FR-55).
            text = question
            if question == state.get("last_question"):
                text = f"{DID_NOT_UNDERSTAND} {question} {EXAMPLES}"
                if question in (ASK_DAY, ASK_NEW_TIME):
                    text += f" {ANY_HINT}"
            return update | {
                "draft": keep,
                "last_question": question,
                "messages": [AIMessage(text)],
            }

        # Stored data that cannot support a booking is said plainly, not guessed around.
        if not any(s.active for s in catalog.services) or not any(
            p.active for p in catalog.professionals
        ):
            return ask(SHOP_NOT_READY, None)
        upcoming = self._shop.upcoming(customer_id)
        if draft.action is Action.BOOK and len(upcoming) >= MAX_UPCOMING:
            # Said before asking to confirm (FR-36), with a way forward (FR-55). The listed
            # order is kept, so that "cancel the second one" works next.
            return update | {
                "draft": None,
                "last_question": None,
                "choices": tuple(a.id for a in upcoming),
                "messages": [AIMessage(replies.limit_reached(upcoming))],
            }
        if request.unknown_names:
            return ask(replies.unknown(request.unknown_names), draft)  # AC-08
        said: list[AIMessage] = []
        if request.usual and draft.action is Action.BOOK:
            usual, draft = self._apply_usual(customer_id, request, draft, catalog, replies)
            if usual is None:
                return ask(f"{NO_USUAL} {replies.ask_service()}", draft)
            said.append(AIMessage(usual))
        if draft.service_id is None:
            return ask(replies.ask_service(), draft)
        problem, draft = self._check_team(customer_id, catalog, replies, draft)
        if problem:
            return ask(problem, draft)
        anytime = request.bare == "any_time"
        if draft.day is None and not anytime:
            reply = ask(ASK_NEW_TIME if draft.action is Action.RESCHEDULE else ASK_DAY, draft)
            return reply | {"messages": [*said, *reply["messages"]]}
        said_something = (
            anytime
            or request.day
            or request.at
            or request.time_of_day
            or request.professional_id
            or request.choice
        )
        if draft.action is Action.RESCHEDULE and not said_something:
            return ask(ASK_NEW_TIME, draft)
        return update | {"draft": draft, "ready": True, "messages": said}

    def _apply_usual(
        self,
        customer_id: CustomerId,
        request: CustomerRequest,
        draft: Draft,
        catalog: Catalog,
        replies: Replies,
    ) -> tuple[str | None, Draft]:
        """Fill what the message left out from the profile, and say what that means (FR-42)."""
        _, profile = self._shop.profiles.view(customer_id)
        if profile is None or profile.usual_service_id is None:
            return None, draft
        service_id = request.service_id or profile.usual_service_id
        preferred = profile.preferred_professional_id
        if not any(
            p.id == preferred and service_id in p.service_ids for p in catalog.professionals
        ):
            preferred = None
        professional_id = request.professional_id or preferred
        draft = replace(draft, service_id=service_id, professional_id=professional_id)
        if not (draft.at or draft.time_of_day):
            draft = replace(draft, time_of_day=profile.preferred_time)
        meaning = replies.usual(profile.usual_service_id, preferred)
        return meaning, draft

    def _check_team(
        self, customer_id: CustomerId, catalog: Catalog, replies: Replies, draft: Draft
    ) -> tuple[str | None, Draft]:
        assert draft.service_id, "asked before"
        able = {
            p.id for p in catalog.professionals if p.active and draft.service_id in p.service_ids
        }
        if not able:
            return replies.nobody_offers(draft.service_id), replace(draft, service_id=None)
        if draft.professional_id and draft.professional_id not in able:  # FR-24
            text = replies.does_not_do(draft.professional_id, draft.service_id)
            return text, replace(draft, professional_id=None)
        _, profile = self._shop.profiles.view(customer_id)
        avoided = profile.avoided_professional_ids if profile else frozenset()
        if draft.professional_id is None and able <= avoided:
            return replies.only_avoided(draft.service_id), draft
        return None, draft

    def _merge(self, draft: Draft, request: CustomerRequest, offered: tuple[Offer, ...]) -> Draft:
        picked = self._picked(request, offered)
        if picked:
            local = picked.period.start.astimezone(self._shop.zone)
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
        day = request.day or draft.day
        # "Move it to 3pm" means the same day as the appointment.
        if day is None and draft.current_start and (at or time_of_day or request.professional_id):
            day = draft.current_start.astimezone(self._shop.zone).date()
        # Moving an appointment keeps its service.
        service_id = request.service_id or draft.service_id
        if draft.action is Action.RESCHEDULE:
            service_id = draft.service_id
        return replace(
            draft,
            service_id=service_id,
            professional_id=request.professional_id or draft.professional_id,
            day=day,
            at=at,
            time_of_day=time_of_day,
        )

    def _picked(self, request: CustomerRequest, offered: tuple[Offer, ...]) -> Offer | None:
        if request.choice and request.choice <= len(offered):
            return offered[request.choice - 1]
        if request.at and request.day is None:
            for offer in offered:
                if offer.period.start.astimezone(self._shop.zone).time() == request.at:
                    return offer
        return None
