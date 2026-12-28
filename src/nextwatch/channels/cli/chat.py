"""Terminal chat with the assistant (FR-50)."""

from collections.abc import Callable
from typing import Protocol

from nextwatch.agent.conversation import Reply
from nextwatch.domain.value_objects.ids import UserId

LEAVE = {"exit", "quit"}
# One conversation per user, so that it continues after a restart (FR-40).
THREAD_ID = "cli"
WELCOME = 'NextWatch. Tell me what you feel like watching. Type "exit" to leave.'


class Chatbot(Protocol):
    def send(self, user_id: UserId, thread_id: str, text: str) -> Reply: ...

    def pending(self, user_id: UserId, thread_id: str) -> Reply | None: ...


def shown(reply: Reply) -> str:
    if not reply.options:
        return reply.text
    return f"{reply.text}\n  [{'] ['.join(reply.options)}]"


def run_chat(
    bot: Chatbot,
    user_id: UserId,
    *,
    read: Callable[[str], str] = input,
    write: Callable[[str], None] = print,
) -> None:
    write(WELCOME)
    if last := bot.pending(user_id, THREAD_ID):
        write(f"Where we stopped:\n{shown(last)}")
    while True:
        try:
            text = read("you> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if text.casefold() in LEAVE:
            break
        if text:
            write(shown(bot.send(user_id, THREAD_ID, text)))
    write("Bye.")
