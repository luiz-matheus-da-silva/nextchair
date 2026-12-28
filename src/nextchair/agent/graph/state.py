"""Data carried between nodes. The customer ID is not here: see design.md, section 3."""

from dataclasses import dataclass
from typing import Annotated, NotRequired, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

from nextchair.agent.schemas.booking import Draft, Proposal
from nextchair.agent.schemas.understanding import CustomerRequest
from nextchair.domain.rules.availability import Offer
from nextchair.domain.value_objects.ids import CustomerId


class ConversationState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    request: NotRequired[CustomerRequest]
    draft: NotRequired[Draft | None]
    offered: NotRequired[tuple[Offer, ...]]
    proposal: NotRequired[Proposal | None]


@dataclass(frozen=True, slots=True)
class Session:
    """Set by the channel, outside anything the model can change (FR-01)."""

    customer_id: CustomerId
