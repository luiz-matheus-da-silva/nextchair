from datetime import UTC, date, datetime, time, timedelta
from uuid import uuid4

import pytest

from nextchair.agent.graph.serialization import state_serializer
from nextchair.agent.schemas.booking import Draft, Proposal
from nextchair.agent.schemas.understanding import CustomerRequest, Intent
from nextchair.domain.entities.customer import TimeOfDay
from nextchair.domain.rules.availability import Offer
from nextchair.domain.value_objects.ids import ProfessionalId, ServiceId
from nextchair.domain.value_objects.time_slot import TimeSlot

START = datetime(2027, 1, 8, 12, tzinfo=UTC)
OFFER = Offer(ProfessionalId(uuid4()), TimeSlot(START, START + timedelta(minutes=30)))


@pytest.mark.parametrize(
    "value",
    [
        CustomerRequest(
            intent=Intent.BOOK, day=date(2027, 1, 8), at=time(14), unknown_names=("perm",)
        ),
        Draft(ServiceId(uuid4()), time_of_day=TimeOfDay.MORNING),
        Proposal(OFFER, "key"),
        (OFFER,),
    ],
)
def test_state_survives_a_checkpoint(value: object) -> None:
    serializer = state_serializer()

    restored = serializer.loads_typed(serializer.dumps_typed(value))

    # A type missing from the list comes back as plain data. Tuples come back as lists.
    assert restored == (list(value) if isinstance(value, tuple) else value)
