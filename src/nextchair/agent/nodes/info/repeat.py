"""Says the last answer again when the customer did not follow it (FR-55). No model call."""

from typing import Any

from langchain_core.messages import AIMessage

from nextchair.agent.graph.state import ConversationState
from nextchair.agent.replies import DID_NOT_UNDERSTAND, EXAMPLES, SAID


class Repeat:
    def __call__(self, state: ConversationState) -> dict[str, Any]:
        said = next((m for m in reversed(state["messages"]) if isinstance(m, AIMessage)), None)
        if said is None:
            return {"messages": [AIMessage(f"{DID_NOT_UNDERSTAND} {EXAMPLES}")]}
        # Asking twice must not quote the quote.
        return {"messages": [AIMessage(SAID + str(said.content).removeprefix(SAID))]}
