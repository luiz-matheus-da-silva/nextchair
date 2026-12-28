"""First node: one model call, then code checks everything it said."""

from collections.abc import Callable
from dataclasses import replace
from datetime import date, time
from typing import Any
from zoneinfo import ZoneInfo

from langchain_core.messages import AIMessage, SystemMessage

from nextchair.agent.graph.state import ConversationState
from nextchair.agent.phrases import ANY_TIME, CLARIFY, GREETINGS, NO, YES, normalized
from nextchair.agent.ports.model import ModelClient
from nextchair.agent.profile_request import asks_for_the_usual, grounded, profile_change
from nextchair.agent.prompts.understand import build_system_prompt
from nextchair.agent.replies import WELCOME
from nextchair.agent.schemas.understanding import CustomerRequest, Intent, Understanding
from nextchair.domain.rules.availability import shop_today
from nextchair.domain.rules.dates import DateKind, DateReference, resolve_date
from nextchair.domain.value_objects.schedule import Weekday
from nextchair.services.ports.catalog import Catalog
from nextchair.services.ports.clock import Clock

# Enough to follow "and with Sam?" without sending the whole history.
RECENT_MESSAGES = 6
# Fixed text: a refusal needs no second model call (NFR-06).
OFF_TOPIC_REPLY = "I can only help with the barbershop: appointments, services and opening hours."


class Understand:
    def __init__(
        self, model: ModelClient, catalog: Callable[[], Catalog], clock: Clock, zone: ZoneInfo
    ) -> None:
        self._model = model
        self._catalog = catalog
        self._clock = clock
        self._zone = zone

    def __call__(self, state: ConversationState) -> dict[str, Any]:
        words = normalized(str(state["messages"][-1].content))
        if words in CLARIFY:
            return {"request": CustomerRequest(intent=Intent.OTHER, bare="clarify")}
        if words in GREETINGS:
            greeting = CustomerRequest(intent=Intent.OTHER, bare="greeting")
            # A waiting confirmation asks its question again instead.
            if state.get("change") or (state.get("ready") and state.get("proposal")):
                return {"request": greeting}
            return {"request": greeting, "messages": [AIMessage(WELCOME)]}
        # Only while we are waiting for a day or time and have listed nothing.
        waiting = state.get("draft") and not (state.get("offered") or state.get("ready"))
        if words in ANY_TIME and waiting and not state.get("change"):
            return {"request": CustomerRequest(intent=Intent.OTHER, bare="any_time")}
        if words in YES | NO:
            # A waiting confirmation reads these itself, so here nothing was asked.
            return {"request": CustomerRequest(intent=Intent.OTHER, bare="yes_no")}
        catalog = self._catalog()
        services = {s.name.casefold(): s for s in catalog.services if s.active}
        professionals = {p.name.casefold(): p for p in catalog.professionals if p.active}
        system = build_system_prompt(
            [s.name for s in services.values()], [p.name for p in professionals.values()]
        )
        said = self._model.generate(
            [SystemMessage(system), *state["messages"][-RECENT_MESSAGES:]], Understanding
        )

        text = str(state["messages"][-1].content)
        usual = asks_for_the_usual(text) and said.intent is not Intent.QUESTION
        usual = usual and said.change is None
        if usual:
            # Only what this message names: a model may copy old details from the history.
            said = said.model_copy(
                update={
                    "service": self._mentioned(said.service, text),
                    "professional": self._mentioned(said.professional, text),
                }
            )
            if said.intent not in (Intent.RESCHEDULE, Intent.CANCEL):
                said = said.model_copy(update={"intent": Intent.BOOK})

        if said.intent is Intent.PROFILE_UPDATE and not usual:
            said = grounded(
                said,
                text,
                services=[s.name for s in services.values()],
                professionals=[p.name for p in professionals.values()],
            )

        service = services.get((said.service or "").casefold())
        professional = professionals.get((said.professional or "").casefold())
        request = CustomerRequest(
            intent=said.intent,
            service_id=service.id if service else None,
            professional_id=professional.id if professional else None,
            unknown_names=tuple(
                name
                for name, found in ((said.service, service), (said.professional, professional))
                if name and not found
            ),
            day=self._date(said),
            at=time.fromisoformat(said.time) if said.time else None,
            time_of_day=said.time_of_day,
            customer_name=said.customer_name,
            choice=said.choice,
            topic=said.topic,
        )
        update: dict[str, Any] = {"request": self._with_profile(request, said, state, usual)}
        # Moving on to something else abandons a change that was waiting for "yes".
        if said.intent not in (Intent.OTHER, Intent.QUESTION, Intent.LIST):
            update["change"] = None
        # A bare name or number may look unrelated, but answers our own question.
        answers_us = said.customer_name or said.choice or state.get("draft")
        if said.intent is Intent.OTHER and not answers_us:
            update["messages"] = [AIMessage(OFF_TOPIC_REPLY)]  # FR-14
        return update

    def _with_profile(
        self,
        request: CustomerRequest,
        said: Understanding,
        state: ConversationState,
        usual: bool,
    ) -> CustomerRequest:
        request = replace(request, usual=usual)
        if said.intent is not Intent.PROFILE_UPDATE or usual:
            return request
        if said.change == "view":
            return replace(request, profile_view=True)
        # A bare name in the middle of a booking answers "What is your name?".
        if said.change is None and said.customer_name and state.get("draft"):
            return request
        change = profile_change(said, request.service_id, request.professional_id)
        return replace(request, profile_change=change)

    def _mentioned(self, name: str | None, text: str) -> str | None:
        return name if name and name.casefold() in text.casefold() else None

    def _date(self, said: Understanding) -> date | None:
        if said.day is None:
            return None
        reference = DateReference(
            DateKind(said.day),
            weekday=Weekday[said.weekday.upper()] if said.weekday else None,
            day=said.day_of_month,
            month=said.month,
        )
        return resolve_date(reference, shop_today(self._clock.now(), self._zone))
