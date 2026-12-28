"""One message in, one reply out. Channels talk to the graph only through this."""

import logging
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, RemoveMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph.state import CompiledStateGraph

from nextwatch.agent.errors import ModelUnavailable
from nextwatch.agent.graph.state import ConversationState, Session
from nextwatch.agent.phrases import NO, YES, normalized
from nextwatch.agent.replies import starters
from nextwatch.agent.summaries import KEEP, LONG, Summarizer
from nextwatch.agent.texts import text as say
from nextwatch.domain.rules.clean import visible
from nextwatch.domain.value_objects.ids import UserId
from nextwatch.domain.value_objects.language import Language
from nextwatch.observability import log_event
from nextwatch.services.ports.clock import Clock

logger = logging.getLogger(__name__)

IDLE_LIMIT = timedelta(minutes=30)
# One conversation per channel. Erasing a user's memory deletes all of them.
THREADS = ("cli", "web")


@dataclass(frozen=True, slots=True)
class Reply:
    text: str
    # What can be answered with, besides free text.
    options: tuple[str, ...] = ()
    cards: tuple[tuple[str, str], ...] = ()
    # True when no model could answer, so that a channel can say so more loudly.
    unavailable: bool = False


class Conversation:
    def __init__(
        self,
        graph: CompiledStateGraph[ConversationState, Session, Any, Any],
        clock: Clock,
        summarizer: Summarizer,
    ) -> None:
        self._graph = graph
        self._clock = clock
        self._summarizer = summarizer

    def send(
        self, user_id: UserId, thread_id: str, text: str, language: Language = Language.EN
    ) -> Reply:
        text = visible(text)  # FR-85
        started = time.perf_counter()
        reply, outcome = self._turn(user_id, thread_id, text, language)
        # One line per turn (NFR-08). Never what was said, and never the account ID, which is
        # all it takes to use an account.
        log_event(
            logger,
            "turn",
            channel=thread_id,
            outcome=outcome,
            duration_ms=round((time.perf_counter() - started) * 1000),
        )
        return reply

    def _turn(
        self, user_id: UserId, thread_id: str, text: str, language: Language
    ) -> tuple[Reply, str]:
        config = self._config(user_id, thread_id)
        values = self._graph.get_state(config).values
        now = self._clock.now()
        if values.get("asking") and self._expired(values.get("last_turn_at"), now):
            # An old "yes" must not erase anything (FR-45).
            self._graph.update_state(config, {"asking": "", "options": ()}, as_node="welcome")
            if normalized(text) in YES | NO:
                return Reply(say("expired", language), _labels(starters(language))), "expired"
        # Tapping an option keeps the language it was offered in; anything else starts from the
        # account's, until reading the message finds another (FR-82).
        offered = {normalized(label) for label in _labels(values.get("options", ()))}
        spoken = values.get("language", language) if normalized(text) in offered else language
        turn: Any = {
            "messages": [HumanMessage(text)],
            "last_turn_at": now,
            "language": spoken,
        }
        try:
            result = self._graph.invoke(turn, config, context=Session(user_id=user_id))
        except ModelUnavailable:
            sorry = say("unavailable", spoken)  # AC-06
            reply = Reply(sorry, _labels(starters(spoken)), unavailable=True)
            return reply, "model_unavailable"
        reply = Reply(
            _since_last_message(result["messages"]),
            _labels(result.get("options", ())),
            _cards(result),
        )
        if result.get("erased"):
            self._delete_history(user_id, thread_id)
            return reply, "erased"
        self._shorten(config, result)
        request = result.get("request")
        return reply, str(request.intent) if request else "unread"

    def _shorten(self, config: RunnableConfig, state: Any) -> None:
        """Replace old messages with a summary once a conversation grows long (FR-46)."""
        messages = state["messages"]
        if len(messages) <= LONG:
            return
        old = messages[:-KEEP]
        summary = self._summarizer.summarize(state.get("summary", ""), old)
        if summary is None:
            return  # tried again on the next turn
        removed = [RemoveMessage(id=m.id) for m in old]
        self._graph.update_state(
            config, {"messages": removed, "summary": summary}, as_node="welcome"
        )

    def _delete_history(self, user_id: UserId, current: str) -> None:
        checkpointer = self._graph.checkpointer
        assert isinstance(checkpointer, BaseCheckpointSaver), "build_graph always sets one"
        for thread_id in {*THREADS, current}:
            checkpointer.delete_thread(f"{user_id}:{thread_id}")

    def pending(
        self, user_id: UserId, thread_id: str, language: Language = Language.EN
    ) -> Reply | None:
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
        options = starters(language) if expired else values.get("options", ())
        return Reply(str(said.content), _labels(options), _cards(values))

    def _config(self, user_id: UserId, thread_id: str) -> RunnableConfig:
        # The user is part of the key, so no one can resume another person's thread.
        return {"configurable": {"thread_id": f"{user_id}:{thread_id}"}}

    def _expired(self, last_turn_at: datetime | None, now: datetime) -> bool:
        return last_turn_at is not None and now - last_turn_at > IDLE_LIMIT


def _labels(options: Any) -> tuple[str, ...]:
    return tuple(option.label for option in options)


def _cards(state: Any) -> tuple[tuple[str, str], ...]:
    return tuple((title_id, reason) for title_id, reason in state.get("cards", ()))


def _since_last_message(messages: list[Any]) -> str:
    replies: list[str] = []
    for message in reversed(messages):
        if message.type == "human":
            break
        replies.insert(0, str(message.content))
    return "\n".join(replies)
