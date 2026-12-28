"""Terminal chat with the assistant (FR-50)."""

from collections.abc import Callable
from typing import Protocol
from uuid import uuid4

from nextchair.domain.value_objects.ids import CustomerId

LEAVE = {"exit", "quit"}
WELCOME = (
    "NextChair. Ask about services and opening hours, or book, move and cancel appointments.\n"
    'Type "exit" to leave.'
)


class Chatbot(Protocol):
    def send(self, customer_id: CustomerId, thread_id: str, text: str) -> str: ...


def run_chat(
    bot: Chatbot,
    customer_id: CustomerId,
    *,
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
) -> None:
    thread_id = str(uuid4())
    write(WELCOME)
    while True:
        try:
            text = read("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.casefold() in LEAVE:
            break
        if text:
            write(bot.send(customer_id, thread_id, text))
    write("Bye.")
