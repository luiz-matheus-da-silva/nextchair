"""The booking conversation against a real database and a scripted model."""

from collections.abc import Sequence
from datetime import datetime, time
from pathlib import Path
from typing import Any
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
from langchain_core.messages import BaseMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import InMemorySaver
from sqlalchemy import Engine, text

from fakes import FixedClock
from nextchair.agent.conversation import Conversation
from nextchair.agent.errors import ModelUnavailable
from nextchair.agent.graph.serialization import state_serializer
from nextchair.agent.schemas.understanding import Intent, Understanding
from nextchair.bootstrap import build_conversation
from nextchair.channels.cli.seed_file import read_catalog
from nextchair.data.repositories.catalog import SqlCatalogWriter
from nextchair.domain.value_objects.ids import CustomerId

Checkpointer = BaseCheckpointSaver[str]
ZONE = ZoneInfo("America/Sao_Paulo")
NOW = datetime(2027, 1, 7, 10, 0, tzinfo=ZONE)  # Thursday
CATALOG = read_catalog(Path(__file__).parents[3] / "seed" / "shop.toml")


def says(**fields: Any) -> Understanding:
    return Understanding(**{"intent": Intent.BOOK, **fields})


HAIRCUT_FRIDAY_2PM = says(service="Haircut", day="tomorrow", time="14:00")
NAME = says(intent=Intent.PROFILE_UPDATE, customer_name="Ana")


class ScriptedModel:
    def __init__(self) -> None:
        self.replies: list[Understanding | Exception] = []

    def generate(self, messages: Sequence[BaseMessage], schema: type[Any]) -> Any:
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


class Chat:
    def __init__(self, engine: Engine, checkpointer: Checkpointer | None = None) -> None:
        self.engine = engine
        self.model = ScriptedModel()
        self.checkpointer = checkpointer or InMemorySaver(serde=state_serializer())
        self.customer = CustomerId(uuid4())
        self.conversation: Conversation
        self.restart(FixedClock(NOW))

    def restart(self, clock: FixedClock) -> None:
        """A new conversation object over the same stored history."""
        self.conversation = build_conversation(
            self.engine, ZONE, self.model, clock, self.checkpointer
        )

    def send(self, message: str, *understood: Understanding | Exception) -> str:
        self.model.replies.extend(understood)
        reply = self.conversation.send(self.customer, "thread", message)
        assert not self.model.replies, "a scripted model reply was not used"
        return reply

    def rows(self) -> list[tuple[str, str]]:
        with self.engine.connect() as connection:
            query = text(
                "SELECT status, to_char(starts_at_local, 'DD HH24:MI') FROM appointment"
                " ORDER BY starts_at_local"
            )
            return [(row[0], row[1]) for row in connection.execute(query)]

    def reach_confirmation(self) -> str:
        assert "name" in self.send("haircut tomorrow at 2pm", HAIRCUT_FRIDAY_2PM)
        return self.send("Ana", NAME)


@pytest.fixture
def chat(engine: Engine) -> Chat:
    SqlCatalogWriter(engine).save(CATALOG)
    return Chat(engine)


def test_booking_asks_the_name_then_confirms(chat: Chat) -> None:
    """FR-02, FR-30."""
    question = chat.reach_confirmation()

    assert "Haircut with" in question
    assert "Friday 08 January at 14:00" in question
    assert chat.rows() == []

    reply = chat.send("Yes, please!")

    assert "Booked" in reply
    assert chat.rows() == [("booked", "08 14:00")]


@pytest.mark.parametrize("answer", ["no", "No thanks."])
def test_no_writes_nothing(chat: Chat, answer: str) -> None:
    """AC-02."""
    chat.reach_confirmation()

    assert "Nothing was booked" in chat.send(answer)
    assert chat.rows() == []


def test_anything_but_a_clear_yes_writes_nothing(chat: Chat) -> None:
    """AC-02."""
    chat.reach_confirmation()

    chat.send("hmm, maybe", says(intent=Intent.OTHER))

    assert chat.rows() == []


def test_change_one_detail_at_confirmation(chat: Chat) -> None:
    """FR-15."""
    chat.reach_confirmation()

    question = chat.send("yes but at 3pm", says(time="15:00"))

    assert "at 15:00" in question
    assert chat.rows() == []
    chat.send("yes")
    assert chat.rows() == [("booked", "08 15:00")]


def test_asks_only_what_is_missing(chat: Chat) -> None:
    """FR-12, FR-22."""
    assert "service" in chat.send("I want to book", says())
    assert "day" in chat.send("haircut", says(service="Haircut"))

    offers = chat.send("tomorrow", says(day="tomorrow"))

    assert "1." in offers
    assert "3." in offers
    assert "4." not in offers
    assert "name" in chat.send("the second one", says(choice=2))


def test_unknown_service_lists_what_exists(chat: Chat) -> None:
    """AC-08."""
    reply = chat.send("a perm please", says(service="perm"))

    assert "perm" in reply
    assert "Beard trim" in reply


def test_taken_time_offers_alternatives(chat: Chat) -> None:
    reply = chat.send(
        "haircut tomorrow at 7am", says(service="Haircut", day="tomorrow", time="07:00")
    )

    assert "not free" in reply
    assert "1." in reply


def test_model_failure_changes_nothing(chat: Chat) -> None:
    """AC-09."""
    reply = chat.send("haircut", ModelUnavailable())

    assert reply == ModelUnavailable.user_message
    assert chat.rows() == []


def test_never_mind_drops_the_draft(chat: Chat) -> None:
    chat.send("a haircut", says(service="Haircut"))

    assert "dropped" in chat.send("never mind", says(intent=Intent.CANCEL))


def test_another_customer_cannot_confirm_my_booking(chat: Chat) -> None:
    """Constitution, rule 5."""
    chat.reach_confirmation()
    chat.customer = CustomerId(uuid4())

    chat.send("yes", says(intent=Intent.OTHER))

    assert chat.rows() == []


def test_booking_time_is_stored_for_the_shop_zone(chat: Chat) -> None:
    chat.reach_confirmation()
    chat.send("yes")

    with chat.engine.connect() as connection:
        lower = connection.execute(text("SELECT lower(period) FROM appointment")).scalar_one()
    assert lower.astimezone(ZONE).time() == time(14, 0)


def test_model_calling_a_draft_change_reschedule_still_changes_the_draft(chat: Chat) -> None:
    """FR-15: nothing is booked yet, so there is nothing to reschedule."""
    chat.reach_confirmation()

    question = chat.send("actually make it 3pm", says(intent=Intent.RESCHEDULE, time="15:00"))

    assert "at 15:00" in question
