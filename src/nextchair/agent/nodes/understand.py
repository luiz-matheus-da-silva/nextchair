"""First node: one model call, then code checks everything it said."""

from collections.abc import Callable
from datetime import date, time
from typing import Any
from zoneinfo import ZoneInfo

from langchain_core.messages import AIMessage, SystemMessage

from nextchair.agent.graph.state import ConversationState
from nextchair.agent.phrases import CLARIFY, NO, YES, normalized
from nextchair.agent.ports.model import ModelClient
from nextchair.agent.prompts.understand import build_system_prompt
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
        update: dict[str, Any] = {"request": request}
        # A bare name or number may look unrelated, but answers our own question.
        answers_us = said.customer_name or said.choice or state.get("draft")
        if said.intent is Intent.OTHER and not answers_us:
            update["messages"] = [AIMessage(OFF_TOPIC_REPLY)]  # FR-14
        return update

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
