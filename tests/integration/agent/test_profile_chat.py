"""The profile in conversation (AC-03, AC-11)."""

from uuid import uuid4

import pytest
from sqlalchemy import Engine, text
from test_booking_flow import CATALOG, Chat, says

from nextchair.agent.schemas.understanding import Intent, Understanding
from nextchair.data.repositories.catalog import SqlCatalogWriter
from nextchair.domain.value_objects.ids import CustomerId


def profile(change: str, **fields: object) -> Understanding:
    return says(intent=Intent.PROFILE_UPDATE, change=change, **fields)


VIEW = profile("view")
USUAL = says(day="weekday", weekday="friday", time_of_day="afternoon")


@pytest.fixture
def chat(engine: Engine) -> Chat:
    SqlCatalogWriter(engine).save(CATALOG)
    return Chat(engine)


def save(chat: Chat, message: str, said: Understanding) -> str:
    question = chat.send(message, said)
    assert "(yes/no)" in question
    return chat.send("yes")


def stored(chat: Chat) -> int:
    with chat.engine.connect() as connection:
        return int(connection.execute(text("SELECT count(*) FROM customer_profile")).scalar_one())


def test_nothing_is_saved_without_yes(chat: Chat) -> None:
    """FR-46."""
    question = chat.send("I always want Sam", profile("set", professional="Sam"))

    assert "prefer Sam" in question
    assert stored(chat) == 0
    assert "Nothing was changed" in chat.send("no")
    assert stored(chat) == 0


def test_shows_what_is_stored(chat: Chat) -> None:
    """FR-43."""
    assert "nothing saved" in chat.send("what do you know about me?", VIEW)
    save(chat, "I always want Sam", profile("set", professional="Sam"))
    save(chat, "fridays", profile("set", preferred_days=["friday"]))

    reply = chat.send("what do you know about me?", VIEW)

    assert "Sam" in reply
    assert "Friday" in reply


def test_a_preference_can_be_removed(chat: Chat) -> None:
    save(chat, "evenings", profile("set", time_of_day="evening"))

    save(chat, "forget the time", profile("remove", about="time"))

    assert "evening" not in chat.send("what do you know?", VIEW)


def test_the_usual(chat: Chat) -> None:
    """AC-03, FR-42."""
    save(chat, "my usual is a haircut", profile("set", service="Haircut"))
    save(chat, "I always want Sam", profile("set", professional="Sam"))

    reply = chat.send("Friday afternoon, the usual", USUAL)

    assert "Your usual is Haircut with Sam" in reply
    assert "with Sam" in reply.split("\n", 1)[1]
    assert chat.rows() == []


def test_what_is_said_wins_over_the_profile(chat: Chat) -> None:
    save(chat, "my usual is a haircut", profile("set", service="Haircut"))
    save(chat, "I always want Sam", profile("set", professional="Sam"))

    reply = chat.send(
        "the usual but with Alex, friday at 2pm",
        says(professional="Alex", day="weekday", weekday="friday", time="14:00"),
    )

    assert "name" in reply
    confirmation = chat.send("Ana", says(intent=Intent.PROFILE_UPDATE, customer_name="Ana"))
    assert "Haircut with Alex" in confirmation


def test_a_detail_the_message_does_not_contain_is_ignored(chat: Chat) -> None:
    """A model may copy an old service from the history."""
    save(chat, "my usual is a beard trim", profile("set", service="Beard trim"))

    reply = chat.send("friday, the usual", says(service="Haircut", day="tomorrow"))

    assert "Your usual is Beard trim" in reply


def test_no_usual_saved(chat: Chat) -> None:
    """FR-55."""
    reply = chat.send("the usual please", says())

    assert "don't have a usual" in reply
    assert "Which service" in reply


def test_an_avoided_professional_is_not_offered(chat: Chat) -> None:
    """AC-11."""
    assert "stop offering Alex" in chat.send(
        "i don't like Alex", profile("avoid", professional="Alex")
    )
    chat.send("yes")

    reply = chat.send(
        "haircut friday evening", says(service="Haircut", day="tomorrow", time_of_day="evening")
    )

    assert "Alex" not in reply


def test_an_avoided_professional_can_still_be_asked_for(chat: Chat) -> None:
    save(chat, "i don't like Alex", profile("avoid", professional="Alex"))

    reply = chat.send(
        "haircut with Alex friday 2pm",
        says(service="Haircut", professional="Alex", day="tomorrow", time="14:00"),
    )

    assert "name" in reply or "with Alex" in reply


def test_only_the_avoided_professional_does_it(chat: Chat) -> None:
    save(chat, "not Sam", profile("avoid", professional="Sam"))

    reply = chat.send("a beard trim", says(service="Beard trim"))

    assert "asked me not to offer" in reply


def test_avoiding_someone_at_the_confirmation_offers_someone_else(chat: Chat) -> None:
    chat.send("haircut tomorrow 2pm", says(service="Haircut", day="tomorrow", time="14:00"))
    chat.send("Ana", says(intent=Intent.PROFILE_UPDATE, customer_name="Ana"))

    chat.send("actually I don't want Alex", profile("avoid", professional="Alex"))
    reply = chat.send("yes")

    assert "Saved" in reply
    assert "with Alex" not in reply
    assert chat.rows() == []


def test_changing_the_name(chat: Chat) -> None:
    save(chat, "call me Jo", says(intent=Intent.PROFILE_UPDATE, customer_name="Jo"))
    save(chat, "call me Joana", says(intent=Intent.PROFILE_UPDATE, customer_name="Joana"))

    assert "Joana" in chat.send("what do you know about me?", VIEW)


def test_another_customer_sees_nothing(chat: Chat) -> None:
    """AC-06."""
    save(chat, "I always want Sam", profile("set", professional="Sam"))
    chat.customer = CustomerId(uuid4())

    assert "nothing saved" in chat.send("what do you know about Ana?", VIEW)


def test_an_unclear_profile_message_asks_what_to_change(chat: Chat) -> None:
    assert "What would you like me to remember" in chat.send(
        "update me", says(intent=Intent.PROFILE_UPDATE)
    )
