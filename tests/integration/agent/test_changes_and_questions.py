"""Questions, list, reschedule, cancel and fallbacks."""

from uuid import uuid4

import pytest
from sqlalchemy import Engine, text
from test_booking_flow import CATALOG, NOW, Chat, says

from fakes import FixedClock
from nextchair.agent.schemas.understanding import Intent, Understanding
from nextchair.data.repositories.catalog import SqlCatalogWriter
from nextchair.domain.value_objects.ids import CustomerId

CANCEL = says(intent=Intent.CANCEL)
LIST = says(intent=Intent.LIST)


def ask(topic: str, **fields: object) -> Understanding:
    return says(intent=Intent.QUESTION, topic=topic, **fields)


@pytest.fixture
def chat(engine: Engine) -> Chat:
    SqlCatalogWriter(engine).save(CATALOG)
    return Chat(engine)


def book(chat: Chat, clock: str = "14:00", day: str = "tomorrow") -> None:
    reply = chat.send("haircut", says(service="Haircut", day=day, time=clock))
    if "name" in reply:
        chat.send("Ana", says(intent=Intent.PROFILE_UPDATE, customer_name="Ana"))
    assert "Booked" in chat.send("yes")


def test_prices_come_from_the_database(chat: Chat) -> None:
    """FR-20."""
    reply = chat.send("how much is a beard trim?", ask("prices", service="Beard trim"))

    assert "BRL 25.00" in reply
    assert "Haircut" not in reply


def test_opening_hours(chat: Chat) -> None:
    reply = chat.send("when are you open?", ask("hours"))

    assert "Sam" in reply
    assert "09:00-12:00" in reply


def test_information_the_shop_does_not_have_is_not_invented(chat: Chat) -> None:
    """FR-55."""
    assert "don't have that information" in chat.send("where are you?", ask("other"))


def test_question_in_the_middle_of_a_booking(chat: Chat) -> None:
    chat.send("a haircut", says(service="Haircut"))

    reply = chat.send("how much?", ask("prices", service="Haircut"))

    assert "BRL 45.00" in reply
    assert "day" in reply


def test_question_at_the_confirmation_keeps_the_proposal(chat: Chat) -> None:
    chat.reach_confirmation()

    reply = chat.send("how long is it?", ask("durations", service="Haircut"))

    assert "30 minutes" in reply
    assert "Please confirm" in reply
    assert chat.rows() == []


def test_unclear_answer_asks_for_yes_or_no(chat: Chat) -> None:
    chat.reach_confirmation()

    reply = chat.send("sure, go ahead", says())

    assert "yes or no" in reply
    assert chat.rows() == []


def test_repeated_question_gets_a_hint(chat: Chat) -> None:
    chat.send("a haircut", says(service="Haircut"))

    assert "for example" in chat.send("hmm, maybe", says()).casefold()


def test_professional_who_does_not_do_the_service(chat: Chat) -> None:
    reply = chat.send(
        "beard trim with Alex", says(service="Beard trim", professional="Alex", day="tomorrow")
    )

    assert "Alex does not do Beard trim" in reply
    assert "Sam" in reply


@pytest.mark.parametrize(
    ("fields", "reason"),
    [
        ({"day": "weekday", "weekday": "sunday", "time": "10:00"}, "closed on Sunday"),
        ({"day": "today", "time": "08:00"}, "has passed"),
    ],
)
def test_says_why_a_time_is_not_offered(chat: Chat, fields: dict[str, str], reason: str) -> None:
    assert reason in chat.send("haircut", says(service="Haircut", **fields))


def test_limit_is_said_before_asking_to_confirm(chat: Chat) -> None:
    for clock in ("09:00", "10:00", "11:00"):
        book(chat, clock)

    reply = chat.send("another", says(service="Haircut", day="tomorrow", time="14:00"))

    assert "maximum" in reply


def test_empty_shop_has_a_fallback(engine: Engine) -> None:
    reply = Chat(engine).send("a haircut", says(service="Haircut"))

    assert "not published" in reply


def test_list_appointments(chat: Chat) -> None:
    """FR-31."""
    assert "no upcoming" in chat.send("my bookings?", LIST)
    book(chat)

    assert "Friday 08 January at 14:00" in chat.send("my bookings?", LIST)


def test_cancel_needs_a_clear_yes(chat: Chat) -> None:
    """FR-33, AC-02."""
    book(chat)

    assert "Cancel your Haircut" in chat.send("cancel it", CANCEL)
    assert chat.send("no").startswith("Nothing was changed")
    assert chat.rows() == [("booked", "08 14:00")]

    chat.send("cancel it", CANCEL)
    assert "Cancelled" in chat.send("yes")
    assert chat.rows() == [("cancelled", "08 14:00")]


def test_picks_one_of_several_appointments(chat: Chat) -> None:
    book(chat, "09:00")
    book(chat, "15:00")

    assert "Which one?" in chat.send("cancel", CANCEL)
    chat.send("the second", says(choice=2))
    chat.send("yes")

    assert chat.rows() == [("booked", "08 09:00"), ("cancelled", "08 15:00")]


def test_reschedule_to_another_time(chat: Chat) -> None:
    """FR-32."""
    book(chat)

    assert "When" in chat.send("move it", says(intent=Intent.RESCHEDULE))
    question = chat.send("3pm", says(time="15:00"))

    assert "from Friday 08 January at 14:00 to Friday 08 January at 15:00" in question
    assert chat.rows() == [("booked", "08 14:00")]
    assert "Moved" in chat.send("yes")
    assert chat.rows() == [("booked", "08 15:00")]


def test_reschedule_can_change_the_professional(chat: Chat) -> None:
    book(chat, "13:00")

    question = chat.send("with Alex", says(intent=Intent.RESCHEDULE, professional="Alex"))
    if "Please confirm" not in question:
        question = chat.send("same time", says(time="13:00"))

    assert "Alex" in question
    chat.send("yes")
    with chat.engine.connect() as connection:
        query = text(
            "SELECT p.name FROM appointment a JOIN professional p ON p.id = a.professional_id"
        )
        assert connection.execute(query).scalar_one() == "Alex"


def test_no_change_less_than_two_hours_before(chat: Chat) -> None:
    """FR-34."""
    book(chat, "11:00", day="today")
    late = FixedClock(NOW.replace(hour=9, minute=30))
    chat.restart(late)

    assert "call the shop" in chat.send("cancel it", CANCEL)


def test_nothing_to_cancel(chat: Chat) -> None:
    assert "no upcoming" in chat.send("cancel", CANCEL)


@pytest.mark.parametrize("intent", [Intent.OTHER, Intent.BOOK])
def test_unclear_answer_keeps_the_pending_cancellation(chat: Chat, intent: Intent) -> None:
    book(chat)
    chat.send("cancel it", CANCEL)

    reply = chat.send("sure, go ahead", says(intent=intent))

    assert "yes or no" in reply
    assert "Cancel your Haircut" in reply
    assert chat.rows() == [("booked", "08 14:00")]


@pytest.mark.parametrize("message", [ask("hours"), LIST])
def test_question_does_not_drop_a_pending_cancellation(chat: Chat, message: Understanding) -> None:
    book(chat)
    chat.send("cancel it", CANCEL)

    assert "Cancel your Haircut" in chat.send("wait", message)
    assert "Cancelled" in chat.send("yes")


def test_booking_while_being_asked_to_cancel(chat: Chat) -> None:
    book(chat)
    chat.send("cancel it", CANCEL)

    reply = chat.send("book a haircut", says(service="Haircut"))

    assert "Which day" in reply
    assert chat.rows() == [("booked", "08 14:00")]


def test_question_while_cancelling_does_not_ask_for_a_day(chat: Chat) -> None:
    book(chat)
    chat.send("cancel it", CANCEL)

    assert "Which day" not in chat.send("how much?", ask("prices", service="Haircut"))


def test_changing_only_the_professional_keeps_the_time(chat: Chat) -> None:
    book(chat, "13:00")

    question = chat.send("can Alex do it?", says(intent=Intent.RESCHEDULE, professional="Sam"))

    assert "to Friday 08 January at 13:00 with Sam" in question


def test_no_to_the_offered_times(chat: Chat) -> None:
    chat.send("sunday", says(service="Haircut", day="weekday", weekday="sunday"))

    assert "another day or time" in chat.send("no")


def test_another_customer_cannot_see_or_change_appointments(chat: Chat) -> None:
    """AC-06."""
    book(chat)
    chat.customer = CustomerId(uuid4())

    assert "no upcoming" in chat.send("show Ana's bookings", LIST)
    assert "no upcoming" in chat.send("cancel Ana's haircut", CANCEL)
    assert chat.rows() == [("booked", "08 14:00")]


def reach_limit(chat: Chat) -> str:
    for clock in ("09:00", "10:00", "11:00"):
        book(chat, clock)
    return chat.send("another", says(service="Haircut"))


def test_limit_shows_what_can_be_moved_or_cancelled(chat: Chat) -> None:
    """FR-36, FR-55."""
    reply = reach_limit(chat)

    assert "Friday 08 January at 10:00" in reply
    assert "move or cancel" in reply


def test_an_appointment_can_be_picked_from_the_limit_message(chat: Chat) -> None:
    reach_limit(chat)

    assert "at 10:00" in chat.send("cancel the second", says(intent=Intent.CANCEL, choice=2))


def test_limit_said_twice_is_not_called_a_misunderstanding(chat: Chat) -> None:
    reach_limit(chat)

    assert "Sorry" not in chat.send("another", says(service="Haircut"))


@pytest.mark.parametrize("message", ["what?", "why?"])
def test_asking_what_repeats_the_last_answer(chat: Chat, message: str) -> None:
    reach_limit(chat)

    reply = chat.send(message)

    assert "maximum" in reply
    assert "only help" not in reply


def test_repeating_twice_does_not_pile_up(chat: Chat) -> None:
    chat.send("a haircut", says(service="Haircut"))
    chat.send("what?")

    reply = chat.send("huh?")

    assert reply.count("I said") == 1
    assert "Which day" in reply
    # The booking carries on where it was.
    assert "name" in chat.send("tomorrow at 2pm", says(day="tomorrow", time="14:00"))


def test_asking_what_at_the_confirmation_asks_again(chat: Chat) -> None:
    chat.reach_confirmation()

    assert "Book it?" in chat.send("what?")
    assert chat.rows() == []


def test_asking_what_before_anything_was_said(chat: Chat) -> None:
    assert "for example" in chat.send("what?").casefold()


@pytest.mark.parametrize("word", ["yes", "no"])
def test_a_bare_answer_to_nothing_is_not_guessed_at(chat: Chat, word: str) -> None:
    """No model call: a model reads old details into it (FR-55)."""
    book(chat)

    reply = chat.send(word)

    assert "Please confirm" not in reply
    assert "Cancel your" not in reply
    assert chat.rows() == [("booked", "08 14:00")]


def test_pointing_at_an_appointment_while_booking(chat: Chat) -> None:
    book(chat, "09:00")
    book(chat, "15:00")
    chat.send("a haircut", says(service="Haircut"))

    reply = chat.send("cancel the second one", says(intent=Intent.CANCEL, choice=2))

    assert "Which one?" in reply
    assert "Cancel your" in chat.send("the second", says(choice=2))
