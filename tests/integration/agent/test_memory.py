"""Conversations kept in PostgreSQL (FR-40) and their expiry (FR-47)."""

from collections.abc import Iterator
from datetime import timedelta

import pytest
from sqlalchemy import Engine
from test_booking_flow import CATALOG, NAME, NOW, Chat, says

from fakes import FixedClock
from nextchair.agent.graph.serialization import state_serializer
from nextchair.agent.schemas.understanding import Intent
from nextchair.data.checkpoints import create_checkpoint_tables, open_checkpointer
from nextchair.data.repositories.catalog import SqlCatalogWriter
from nextchair.domain.value_objects.ids import CustomerId


@pytest.fixture
def url(engine: Engine) -> str:
    SqlCatalogWriter(engine).save(CATALOG)
    url = engine.url.render_as_string(hide_password=False)
    create_checkpoint_tables(url)
    create_checkpoint_tables(url)  # Running migrate twice must be safe.
    return url


class Processes:
    """Each call is a new run of the program: new connections, nothing kept in memory."""

    def __init__(self, engine: Engine, url: str) -> None:
        self._engine = engine
        self._url = url
        self.customer: CustomerId | None = None

    def start(self, minutes_later: int = 0) -> Iterator[Chat]:
        with open_checkpointer(self._url, state_serializer()) as checkpointer:
            chat = Chat(self._engine, checkpointer)
            chat.restart(FixedClock(NOW + timedelta(minutes=minutes_later)))
            self.customer = chat.customer = self.customer or chat.customer
            yield chat


@pytest.fixture
def processes(engine: Engine, url: str) -> Processes:
    return Processes(engine, url)


def test_a_pending_confirmation_survives_a_restart(processes: Processes) -> None:
    """AC-10, NFR-04."""
    for chat in processes.start():
        chat.reach_confirmation()

    for chat in processes.start(minutes_later=29):
        pending = chat.conversation.pending(chat.customer, "thread")
        assert pending and "Book it?" in pending
        assert "Booked" in chat.send("yes")
        chat.send("yes", says(intent=Intent.OTHER))
        assert chat.rows() == [("booked", "08 14:00")]


def test_a_half_finished_booking_survives_a_restart(processes: Processes) -> None:
    for chat in processes.start():
        chat.send("a haircut with Sam", says(service="Haircut", professional="Sam"))

    for chat in processes.start(minutes_later=5):
        assert "Which day" in (chat.conversation.pending(chat.customer, "thread") or "")
        reply = chat.send("tomorrow at 2pm", says(day="tomorrow", time="14:00"))
        assert "name" in reply
        assert "Haircut with Sam" in chat.send("Ana", NAME)


def test_an_old_yes_writes_nothing(processes: Processes) -> None:
    """FR-47, AC-10."""
    for chat in processes.start():
        chat.reach_confirmation()

    for chat in processes.start(minutes_later=31):
        assert chat.conversation.pending(chat.customer, "thread") is None
        assert "Nothing was changed" in chat.send("yes")
        assert chat.rows() == []


def test_a_message_after_expiry_starts_afresh(processes: Processes) -> None:
    for chat in processes.start():
        chat.reach_confirmation()

    for chat in processes.start(minutes_later=120):
        reply = chat.send("a haircut", says(service="Haircut"))
        assert reply.startswith("It has been a while")
        assert "Which day" in reply


def test_each_message_restarts_the_thirty_minutes(processes: Processes) -> None:
    for chat in processes.start():
        chat.reach_confirmation()
    for chat in processes.start(minutes_later=20):
        chat.send("sure", says(intent=Intent.OTHER))

    for chat in processes.start(minutes_later=45):
        assert "Booked" in chat.send("yes")


def test_nothing_unfinished_means_nothing_to_say(processes: Processes) -> None:
    for chat in processes.start():
        chat.reach_confirmation()
        chat.send("yes")

    for chat in processes.start(minutes_later=60):
        assert chat.conversation.pending(chat.customer, "thread") is None
        reply = chat.send("a haircut", says(service="Haircut"))
        assert not reply.startswith("It has been a while")


def test_another_customer_does_not_resume_it(processes: Processes) -> None:
    for chat in processes.start():
        chat.reach_confirmation()

    processes.customer = None
    for chat in processes.start():
        assert chat.conversation.pending(chat.customer, "thread") is None
        chat.send("yes", says(intent=Intent.OTHER))
        assert chat.rows() == []


def test_stored_state_is_rebuilt_without_warnings(
    processes: Processes, caplog: pytest.LogCaptureFixture
) -> None:
    for chat in processes.start():
        chat.send("a haircut", says(service="Haircut", day="tomorrow", time_of_day="morning"))
        chat.send("9", says(time="09:00"))
    for chat in processes.start(minutes_later=1):
        chat.send("Ana", NAME)
        assert "Booked" in chat.send("yes")

    assert not [
        r
        for r in caplog.records
        if "serializ" in r.getMessage().lower() or "unregistered" in r.getMessage().lower()
    ]
