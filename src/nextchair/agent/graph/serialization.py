"""The types a checkpoint may contain. LangGraph refuses to rebuild any other class."""

from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

from nextchair.agent.schemas.booking import Action, Draft, Proposal
from nextchair.agent.schemas.understanding import CustomerRequest, Intent
from nextchair.domain.entities.customer import TimeOfDay
from nextchair.domain.rules.availability import Offer
from nextchair.domain.value_objects.profile_change import Fact, ProfileChange
from nextchair.domain.value_objects.schedule import Weekday
from nextchair.domain.value_objects.time_slot import TimeSlot

STATE_TYPES = (
    CustomerRequest,
    Intent,
    Draft,
    Proposal,
    Offer,
    TimeSlot,
    TimeOfDay,
    Action,
    ProfileChange,
    Fact,
    Weekday,
)


def state_serializer() -> JsonPlusSerializer:
    return JsonPlusSerializer(
        allowed_msgpack_modules=[(kind.__module__, kind.__name__) for kind in STATE_TYPES]
    )
