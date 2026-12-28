from datetime import datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from nextchair.domain.entities.customer import CustomerProfile, TimeOfDay
from nextchair.domain.errors import ValidationFailed
from nextchair.domain.value_objects.ids import CustomerId, ProfessionalId, ServiceId
from nextchair.domain.value_objects.profile_change import Fact, ProfileChange
from nextchair.domain.value_objects.schedule import Weekday

NOW = datetime(2027, 1, 7, 10, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
LATER = NOW + timedelta(days=1)
SAM, ALEX = ProfessionalId(uuid4()), ProfessionalId(uuid4())


def profile(**fields: object) -> CustomerProfile:
    return CustomerProfile(customer_id=CustomerId(uuid4()), updated_at=NOW, **fields)  # type: ignore[arg-type]


def test_a_change_makes_a_new_version() -> None:
    before = profile()
    service = ServiceId(uuid4())

    after = before.apply(ProfileChange(usual_service_id=service), LATER)

    assert (after.usual_service_id, after.version, after.updated_at) == (service, 2, LATER)
    assert before.usual_service_id is None


def test_nothing_new_keeps_the_version() -> None:
    before = profile(preferred_time=TimeOfDay.MORNING)

    assert before.apply(ProfileChange(preferred_time=TimeOfDay.MORNING), LATER) is before


def test_avoiding_the_preferred_professional_drops_the_preference() -> None:
    after = profile(preferred_professional_id=ALEX).apply(
        ProfileChange(avoided_professional_id=ALEX), LATER
    )

    assert after.preferred_professional_id is None
    assert after.avoided_professional_ids == {ALEX}


def test_preferring_someone_stops_avoiding_them() -> None:
    after = profile(avoided_professional_ids=frozenset({ALEX})).apply(
        ProfileChange(preferred_professional_id=ALEX), LATER
    )

    assert after.avoided_professional_ids == frozenset()


def test_preferred_and_avoided_cannot_be_the_same_person() -> None:
    with pytest.raises(ValidationFailed):
        profile(preferred_professional_id=SAM, avoided_professional_ids=frozenset({SAM}))


def test_forgetting_removes_one_fact_only() -> None:
    before = profile(preferred_time=TimeOfDay.EVENING, preferred_days=frozenset({Weekday.FRIDAY}))

    after = before.apply(ProfileChange(forget=Fact.TIME), LATER)

    assert after.preferred_time is None
    assert after.preferred_days == {Weekday.FRIDAY}


def test_forgetting_a_named_professional_allows_them_again() -> None:
    before = profile(avoided_professional_ids=frozenset({ALEX, SAM}))

    after = before.apply(ProfileChange(forget=Fact.PROFESSIONAL, forgotten_id=ALEX), LATER)

    assert after.avoided_professional_ids == {SAM}


def test_notes_are_added_not_replaced() -> None:
    after = profile(notes="Short sides").apply(ProfileChange(note="Sensitive scalp"), LATER)

    assert after.notes == "Short sides; Sensitive scalp"
