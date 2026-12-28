from collections.abc import Sequence
from datetime import date, datetime, time
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pytest
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from fakes import FixedClock
from nextchair.agent.errors import ModelUnavailable
from nextchair.agent.nodes.understand import OFF_TOPIC_REPLY, Understand
from nextchair.agent.schemas.understanding import Intent, Understanding
from nextchair.channels.cli.seed_file import read_catalog

ZONE = ZoneInfo("America/Sao_Paulo")
CATALOG = read_catalog(Path(__file__).parents[3] / "seed" / "shop.toml")
HAIRCUT = CATALOG.services[0]
SAM = CATALOG.professionals[0]
THURSDAY_NIGHT = datetime(2027, 1, 7, 23, 30, tzinfo=ZONE)


class FakeClient:
    def __init__(self, reply: Understanding | Exception) -> None:
        self.reply = reply
        self.messages: list[Any] = []

    def generate(self, messages: Sequence[BaseMessage], schema: type[Any]) -> Any:
        self.messages = list(messages)
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def run(reply: Understanding, *history: HumanMessage) -> tuple[dict[str, Any], FakeClient]:
    client = FakeClient(reply)
    node = Understand(client, lambda: CATALOG, FixedClock(THURSDAY_NIGHT), ZONE)
    return node({"messages": list(history) or [HumanMessage("hi")]}), client


def test_names_and_dates_are_resolved_by_code() -> None:
    """AC-04: 'tomorrow' on Thursday 23:30 in the shop is Friday."""
    reply = Understanding(
        intent=Intent.BOOK, service="haircut", professional="SAM", day="tomorrow", time="14:00"
    )

    update, _ = run(reply)

    request = update["request"]
    assert (request.intent, request.day) == (Intent.BOOK, date(2027, 1, 8))
    assert (request.service_id, request.professional_id) == (HAIRCUT.id, SAM.id)
    assert request.at == time(14, 0)
    assert "messages" not in update


def test_unknown_names_are_kept_and_not_guessed() -> None:
    update, _ = run(Understanding(intent=Intent.BOOK, service="Perm", professional="Kim"))

    request = update["request"]
    assert (request.service_id, request.professional_id) == (None, None)
    assert request.unknown_names == ("Perm", "Kim")


def test_off_topic_is_refused_without_a_second_model_call() -> None:
    """FR-14."""
    update, _ = run(Understanding(intent=Intent.OTHER))

    assert update["messages"] == [AIMessage(OFF_TOPIC_REPLY)]


def test_prompt_has_the_catalogue_and_only_recent_messages() -> None:
    history = [HumanMessage(f"message {number}") for number in range(20)]

    _, client = run(Understanding(intent=Intent.QUESTION), *history)

    system, *rest = client.messages
    assert isinstance(system, SystemMessage)
    assert "Beard trim" in str(system.content)
    assert "Sam" in str(system.content)
    assert [m.content for m in rest] == [f"message {number}" for number in range(14, 20)]


def test_invalid_time_from_the_model_is_ignored() -> None:
    update, _ = run(Understanding(intent=Intent.BOOK, time="25:99"))

    assert update["request"].at is None


def test_model_failure_is_not_hidden() -> None:
    node = Understand(
        FakeClient(ModelUnavailable()), lambda: CATALOG, FixedClock(THURSDAY_NIGHT), ZONE
    )

    with pytest.raises(ModelUnavailable):
        node({"messages": [HumanMessage("hi")]})
