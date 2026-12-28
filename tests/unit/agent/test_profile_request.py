"""A small model copies details from the prompt's examples: only what was said is kept."""

from typing import Any

from nextchair.agent.profile_request import grounded
from nextchair.agent.schemas.understanding import Intent, Understanding

SERVICES = ("Haircut", "Beard trim")
PROFESSIONALS = ("Sam", "Alex")


def ground(text: str, **fields: Any) -> Understanding:
    said = Understanding(intent=Intent.PROFILE_UPDATE, **fields)
    return grounded(said, text, services=SERVICES, professionals=PROFESSIONALS)


def test_invented_details_are_dropped() -> None:
    said = ground(
        "please stop booking me with Sam",
        change="avoid",
        preferred_days=["friday"],
        note="allergic to talc",
    )

    assert (said.professional, said.preferred_days, said.note) == ("Sam", None, None)


def test_said_details_are_kept() -> None:
    said = ground(
        "remember I like fridays in the morning, and I have a sensitive scalp",
        change="set",
        preferred_days=["friday"],
        time_of_day="morning",
        note="sensitive scalp",
    )

    assert said.preferred_days == ["friday"]
    assert said.time_of_day == "morning"
    assert said.note == "sensitive scalp"


def test_a_service_put_in_the_wrong_field_is_found() -> None:
    said = ground("my usual is a beard trim", change="set", note="beard trim")

    assert said.service == "Beard trim"
    assert said.note is None


def test_two_names_are_not_guessed_between() -> None:
    assert ground("Sam rather than Alex", change="set").professional is None
