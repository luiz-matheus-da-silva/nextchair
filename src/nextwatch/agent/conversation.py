"""One message in, one reply out. Channels talk to the graph only through this."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph

from nextwatch.agent.errors import ModelUnavailable
from nextwatch.agent.graph.state import ConversationState, Session
from nextwatch.agent.phrases import NO, YES, normalized
from nextwatch.agent.replies import EXPIRED, STARTERS
from nextwatch.domain.value_objects.ids import UserId
from nextwatch.services.ports.clock import Clock

IDLE_LIMIT = timedelta(minutes=30)
# One conversation per channel. Erasing a user's memory deletes all of them.
THREADS = ("cli", "web")


@dataclass(frozen=True, slots=True)
class Reply:
    text: str
    # What can be answered with, besides free text.
    options: tuple[str, ...] = ()


class Conversation:
    def __init__(
        self,
        graph: CompiledStateGraph[ConversationState, Session, Any, Any],
        clock: Clock,
    ) -> None:
        self._graph = graph
        self._clock = clock

    def send(self, user_id: UserId, thread_id: str, text: str) -> Reply:
        config = self._config(user_id, thread_id)
        values = self._graph.get_state(config).values
        now = self._clock.now()
        if values.get("asking") and self._expired(values.get("last_turn_at"), now):
            # An old "yes" must not erase anything (FR-45).
            self._graph.update_state(config, {"asking": "", "options": ()}, as_node="welcome")
            if normalized(text) in YES | NO:
                return Reply(EXPIRED, _labels(STARTERS))
        turn: Any = {"messages": [HumanMessage(text)], "last_turn_at": now}
        try:
            result = self._graph.invoke(turn, config, context=Session(user_id=user_id))
        except ModelUnavailable as error:
            return Reply(error.user_message, _labels(STARTERS))  # AC-06
        reply = Reply(_since_last_message(result["messages"]), _labels(result.get("options", ())))
        if result.get("erased"):
            self._delete_history(user_id, thread_id)
        return reply

    def _delete_history(self, user_id: UserId, current: str) -> None:
        checkpointer = self._graph.checkpointer
        assert isinstance(checkpointer, BaseCheckpointSaver), "build_graph always sets one"
        for thread_id in {*THREADS, current}:
            checkpointer.delete_thread(f"{user_id}:{thread_id}")

    def pending(self, user_id: UserId, thread_id: str) -> Reply | None:
        """The last thing said, to show to a returning user (FR-40)."""
        values = self._graph.get_state(self._config(user_id, thread_id)).values
        said = next(
            (m for m in reversed(values.get("messages", [])) if isinstance(m, AIMessage)), None
        )
        if said is None:
            return None
        expired = values.get("asking") and self._expired(
            values.get("last_turn_at"), self._clock.now()
        )
        options = STARTERS if expired else values.get("options", ())
        return Reply(str(said.content), _labels(options))

    def _config(self, user_id: UserId, thread_id: str) -> RunnableConfig:
        # The user is part of the key, so no one can resume another person's thread.
        return {"configurable": {"thread_id": f"{user_id}:{thread_id}"}}

    def _expired(self, last_turn_at: datetime | None, now: datetime) -> bool:
        return last_turn_at is not None and now - last_turn_at > IDLE_LIMIT


def _labels(options: Any) -> tuple[str, ...]:
    return tuple(option.label for option in options)


def _since_last_message(messages: list[Any]) -> str:
    replies: list[str] = []
    for message in reversed(messages):
        if message.type == "human":
            break
        replies.insert(0, str(message.content))
    return "\n".join(replies)
