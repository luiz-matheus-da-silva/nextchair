"""Data carried between nodes. The customer ID is not here: see design.md, section 3."""

from typing import Annotated, NotRequired, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

from nextchair.agent.schemas.understanding import CustomerRequest


class ConversationState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    request: NotRequired[CustomerRequest]
