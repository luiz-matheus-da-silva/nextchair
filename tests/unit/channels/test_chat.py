"""The terminal loop (FR-50) and the customer ID given outside the conversation (FR-01)."""

from collections.abc import Iterator
from uuid import uuid4

import pytest

from nextchair.channels.cli.chat import run_chat
from nextchair.channels.cli.main import build_parser
from nextchair.domain.value_objects.ids import CustomerId


class EchoBot:
    def __init__(self, waiting: str | None = None) -> None:
        self.waiting = waiting
        self.received: list[tuple[CustomerId, str, str]] = []

    def send(self, customer_id: CustomerId, thread_id: str, text: str) -> str:
        self.received.append((customer_id, thread_id, text))
        return f"you said {text}"

    def pending(self, customer_id: CustomerId, thread_id: str) -> str | None:
        return self.waiting


def chat(*typed: str | type[BaseException]) -> tuple[EchoBot, list[str]]:
    lines: Iterator[str | type[BaseException]] = iter(typed)
    bot = EchoBot()
    shown: list[str] = []

    def read(prompt: str) -> str:
        line = next(lines)
        if isinstance(line, str):
            return line
        raise line

    run_chat(bot, CustomerId(uuid4()), read=read, write=shown.append)
    return bot, shown


def test_sends_each_message_and_shows_the_reply() -> None:
    bot, shown = chat("hello", "bye now", "exit")

    assert [text for _, _, text in bot.received] == ["hello", "bye now"]
    assert "you said hello" in shown
    # One conversation per run, for one customer.
    assert len({(customer, thread) for customer, thread, _ in bot.received}) == 1


def test_blank_lines_are_not_sent() -> None:
    bot, _ = chat("", "   ", "quit")

    assert bot.received == []


@pytest.mark.parametrize("ending", [EOFError, KeyboardInterrupt])
def test_end_of_input_leaves_quietly(ending: type[BaseException]) -> None:
    bot, shown = chat(ending)

    assert bot.received == []
    assert shown[-1] == "Bye."


def test_customer_id_comes_from_the_command_line() -> None:
    wanted = uuid4()

    assert build_parser().parse_args(["chat", "--customer", str(wanted)]).customer == wanted
    assert build_parser().parse_args(["chat"]).customer is None


def test_an_invalid_customer_id_is_refused() -> None:
    with pytest.raises(SystemExit):
        build_parser().parse_args(["chat", "--customer", "Ana"])


def test_one_thread_per_customer_across_runs() -> None:
    """FR-40."""
    first, _ = chat("hello", "exit")
    second, _ = chat("again", "exit")

    assert first.received[0][1] == second.received[0][1]


def test_shows_what_was_left_waiting() -> None:
    bot = EchoBot(waiting="Book it? (yes/no)")
    shown: list[str] = []

    run_chat(bot, CustomerId(uuid4()), read=lambda _: "exit", write=shown.append)

    assert "Book it? (yes/no)" in shown[1]
