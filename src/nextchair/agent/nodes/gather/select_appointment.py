"""Finds which appointment the customer wants to cancel or move."""

from dataclasses import replace
from typing import Any
from uuid import uuid4

from langchain_core.messages import AIMessage
from langgraph.runtime import Runtime

from nextchair.agent.graph.state import ConversationState, Session
from nextchair.agent.nodes.context import Shop
from nextchair.agent.replies import NO_APPOINTMENTS, TOO_LATE
from nextchair.agent.schemas.booking import Action, Draft, Proposal
from nextchair.agent.schemas.understanding import CustomerRequest, Intent
from nextchair.domain.entities.appointment import Appointment
from nextchair.domain.rules.availability import Offer
from nextchair.domain.value_objects.ids import AppointmentId
from nextchair.services.use_cases.changes import NOTICE


class SelectAppointment:
    def __init__(self, shop: Shop) -> None:
        self._shop = shop

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        request = state["request"]
        action = self._action(request, state.get("draft"))
        upcoming = self._shop.upcoming(runtime.context.customer_id)
        update: dict[str, Any] = {"offered": (), "proposal": None, "ready": False, "choices": ()}

        def stop(text: str, keep: Draft | None = None) -> dict[str, Any]:
            return update | {"draft": keep, "messages": [AIMessage(text)]}

        if not upcoming:
            return stop(NO_APPOINTMENTS)
        chosen = self._chosen(request, state.get("choices", ()), upcoming, action)
        if chosen is None:
            listed = self._shop.replies().appointments(upcoming, "Your appointments:")
            asked = stop(f"{listed}\nWhich one?", Draft(action=action))
            return asked | {"choices": tuple(a.id for a in upcoming)}
        # Said now, not after the customer has confirmed (FR-34).
        if chosen.period.start - self._shop.clock.now() < NOTICE:
            return stop(TOO_LATE)

        selected = Draft(
            service_id=chosen.service_id,
            professional_id=chosen.professional_id,
            action=action,
            appointment_id=chosen.id,
            current_start=chosen.period.start,
            version=chosen.version,
        )
        if action is Action.CANCEL:
            proposal = Proposal(Offer(chosen.professional_id, chosen.period), str(uuid4()))
            return update | {"draft": selected, "proposal": proposal, "ready": True}
        # Changing only the day or the professional keeps the time of day.
        if (request.day or request.professional_id) and not (request.at or request.time_of_day):
            local = chosen.period.start.astimezone(self._shop.zone)
            selected = replace(selected, at=local.time())
        return update | {"draft": selected}

    def _action(self, request: CustomerRequest, draft: Draft | None) -> Action:
        if request.intent is Intent.CANCEL:
            return Action.CANCEL
        if request.intent is Intent.RESCHEDULE:
            return Action.RESCHEDULE
        # A number or a day, answering "which one?".
        assert draft, "only a pending selection routes here"
        return draft.action

    def _chosen(
        self,
        request: CustomerRequest,
        choices: tuple[AppointmentId, ...],
        upcoming: tuple[Appointment, ...],
        action: Action,
    ) -> Appointment | None:
        if request.choice and request.choice <= len(choices):
            wanted = choices[request.choice - 1]
            return next((a for a in upcoming if a.id == wanted), None)
        if len(upcoming) == 1:
            return upcoming[0]
        # For a move, a day in the message is the new day, so it cannot identify the old one.
        if action is Action.CANCEL and request.day:
            same_day = [
                a
                for a in upcoming
                if a.period.start.astimezone(self._shop.zone).date() == request.day
            ]
            if len(same_day) == 1:
                return same_day[0]
        return None
