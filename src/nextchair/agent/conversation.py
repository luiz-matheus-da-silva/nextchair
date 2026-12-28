"""One message in, one reply out. Channels talk to the graph only through this."""

from typing import Any

from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command, StateSnapshot

from nextchair.agent.errors import ModelUnavailable
from nextchair.agent.expiry import has_expired, is_unfinished
from nextchair.agent.graph.state import ConversationState, Session
from nextchair.agent.phrases import NO, YES, normalized
from nextchair.agent.replies import EXPIRED
from nextchair.domain.value_objects.ids import CustomerId
from nextchair.services.ports.clock import Clock


class Conversation:
    def __init__(
        self,
        graph: CompiledStateGraph[ConversationState, Session, Any, Any],
        clock: Clock,
    ) -> None:
        self._graph = graph
        self._clock = clock

    def send(self, customer_id: CustomerId, thread_id: str, text: str) -> str:
        config = self._config(customer_id, thread_id)
        snapshot = self._graph.get_state(config)
        waiting = bool(snapshot.interrupts)
        notice: list[str] = []
        if self._expired(snapshot):
            self._drop_unfinished(config)
            waiting = False
            notice = [EXPIRED]
            # It answered a question that no longer stands, so there is nothing to interpret.
            if normalized(text) in YES | NO:
                return EXPIRED

        now = self._clock.now()
        turn: Any = (
            Command(resume=text, update={"last_turn_at": now})
            if waiting
            else {"messages": [HumanMessage(text)], "last_turn_at": now}
        )
        try:
            result = self._graph.invoke(turn, config, context=Session(customer_id))
        except ModelUnavailable as error:
            return "\n".join([*notice, error.user_message])  # AC-09
        # Everything said since the customer's last message, then any pending question.
        replies: list[str] = []
        for message in reversed(result["messages"]):
            if message.type == "human":
                break
            replies.insert(0, str(message.content))
        if interrupts := result.get("__interrupt__"):
            replies.append(str(interrupts[0].value))
        return "\n".join(notice + replies)

    def pending(self, customer_id: CustomerId, thread_id: str) -> str | None:
        """What the assistant was waiting for, to show to a returning customer."""
        snapshot = self._graph.get_state(self._config(customer_id, thread_id))
        unfinished = is_unfinished(snapshot.values, waiting=bool(snapshot.interrupts))
        if not unfinished or self._expired(snapshot):
            return None
        if snapshot.interrupts:
            return str(snapshot.interrupts[0].value)
        return str(snapshot.values["messages"][-1].content)

    def _config(self, customer_id: CustomerId, thread_id: str) -> RunnableConfig:
        # The customer is part of the key, so no one can resume another person's thread.
        return {"configurable": {"thread_id": f"{customer_id}:{thread_id}"}}

    def _expired(self, snapshot: StateSnapshot) -> bool:
        unfinished = is_unfinished(snapshot.values, waiting=bool(snapshot.interrupts))
        return unfinished and has_expired(snapshot.values.get("last_turn_at"), self._clock.now())

    def _drop_unfinished(self, config: RunnableConfig) -> None:
        # Written as the last node of a turn, which also discards a waiting confirmation. The
        # notice stays in the history, so that the model does not carry old details forward.
        self._graph.update_state(
            config,
            {
                "draft": None,
                "proposal": None,
                "ready": False,
                "offered": (),
                "choices": (),
                "change": None,
                "last_question": None,
                "messages": [AIMessage(EXPIRED)],
            },
            as_node="fallback",
        )
