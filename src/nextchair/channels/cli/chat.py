"""Terminal chat with the assistant (FR-50)."""

from collections.abc import Callable
from typing import Protocol

from nextchair.domain.value_objects.ids import CustomerId

LEAVE = {"exit", "quit"}
# One conversation per customer, so that it continues after a restart (FR-40).
THREAD_ID = "cli"
WELCOME = (
    "NextChair. Ask about services and opening hours, or book, move and cancel appointments.\n"
    'Type "exit" to leave.'
)


class Chatbot(Protocol):
    def send(self, customer_id: CustomerId, thread_id: str, text: str) -> str: ...

    def pending(self, customer_id: CustomerId, thread_id: str) -> str | None: ...


def run_chat(
    bot: Chatbot,
    customer_id: CustomerId,
    *,
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
) -> None:
    write(WELCOME)
    if waiting := bot.pending(customer_id, THREAD_ID):
        write(f"Where we stopped:\n{waiting}")
    while True:
        try:
            text = read("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.casefold() in LEAVE:
            break
        if text:
            write(bot.send(customer_id, THREAD_ID, text))
    write("Bye.")
