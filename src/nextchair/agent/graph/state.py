"""Data carried between nodes. The customer ID is not here: see design.md, section 3."""

from dataclasses import dataclass
from datetime import datetime
from typing import Annotated, NotRequired, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

from nextchair.agent.schemas.booking import Draft, Proposal
from nextchair.agent.schemas.understanding import CustomerRequest
from nextchair.domain.rules.availability import Offer
from nextchair.domain.value_objects.ids import AppointmentId, CustomerId
from nextchair.domain.value_objects.profile_change import ProfileChange


class ConversationState(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]
    request: NotRequired[CustomerRequest]
    draft: NotRequired[Draft | None]
    offered: NotRequired[tuple[Offer, ...]]
    proposal: NotRequired[Proposal | None]
    # Appointments listed for the customer to pick one.
    choices: NotRequired[tuple[AppointmentId, ...]]
    # True when the proposal is complete and only needs a "yes".
    ready: NotRequired[bool]
    # To notice that we are about to repeat ourselves (FR-55).
    last_question: NotRequired[str | None]
    # When the customer last wrote, to expire unfinished work (FR-47).
    last_turn_at: NotRequired[datetime]
    # A profile change waiting for "yes", and the version the customer was shown.
    change: NotRequired[ProfileChange | None]
    change_version: NotRequired[int]


@dataclass(frozen=True, slots=True)
class Session:
    """Set by the channel, outside anything the model can change (FR-01)."""

    customer_id: CustomerId
