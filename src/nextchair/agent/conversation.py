"""One message in, one reply out. Channels talk to the graph only through this."""

from typing import Any

from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command

from nextchair.agent.errors import ModelUnavailable
from nextchair.agent.graph.state import ConversationState, Session
from nextchair.domain.value_objects.ids import CustomerId


class Conversation:
    def __init__(self, graph: CompiledStateGraph[ConversationState, Session, Any, Any]) -> None:
        self._graph = graph

    def send(self, customer_id: CustomerId, thread_id: str, text: str) -> str:
        # The customer is part of the key, so no one can resume another person's thread.
        config: RunnableConfig = {"configurable": {"thread_id": f"{customer_id}:{thread_id}"}}
        waiting = bool(self._graph.get_state(config).interrupts)
        turn: Any = Command(resume=text) if waiting else {"messages": [HumanMessage(text)]}
        try:
            result = self._graph.invoke(turn, config, context=Session(customer_id))
        except ModelUnavailable as error:
            return error.user_message  # AC-09
        # Everything said since the customer's last message, then any pending question.
        replies: list[str] = []
        for message in reversed(result["messages"]):
            if message.type == "human":
                break
            replies.insert(0, str(message.content))
        if interrupts := result.get("__interrupt__"):
            replies.append(str(interrupts[0].value))
        return "\n".join(replies)
