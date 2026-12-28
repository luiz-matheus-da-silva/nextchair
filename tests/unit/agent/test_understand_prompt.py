import json

import pytest
from pydantic import ValidationError

from nextchair.agent.prompts.understand import build_system_prompt
from nextchair.agent.schemas.understanding import Intent, Understanding

SERVICES = ["Haircut", "Beard trim"]
PROFESSIONALS = ["Sam", 'Alex "Lex"']


def prompt() -> dict[str, object]:
    document = json.loads(build_system_prompt(SERVICES, PROFESSIONALS))
    assert isinstance(document, dict)
    return document


def test_prompt_is_one_json_document() -> None:
    document = prompt()

    assert {"role", "goal", "shop", "intents", "fields", "rules", "examples"} <= document.keys()
    assert document["shop"] == {"services": SERVICES, "professionals": PROFESSIONALS}


def test_every_example_is_a_valid_output() -> None:
    examples = prompt()["examples"]
    assert isinstance(examples, list)

    outputs = [Understanding.model_validate(example["output"]) for example in examples]

    assert len(outputs) >= 20
    assert {output.intent for output in outputs} == set(Intent)


@pytest.mark.parametrize(
    "output",
    [
        {"intent": "buy"},
        {"intent": "book", "time": "25:00"},
        {"intent": "book", "time": "3pm"},
        {"intent": "book", "day": "calendar"},
        {"intent": "book", "day": "calendar", "day_of_month": 32},
        {"intent": "book", "day": "calendar", "day_of_month": 3, "month": 13},
        {"intent": "book", "day": "weekday"},
        {"intent": "book", "service": "x" * 81},
        {"intent": "book", "price": 1},
    ],
)
def test_invalid_output_is_rejected(output: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        Understanding.model_validate(output)


def test_blank_text_means_not_said() -> None:
    said = Understanding.model_validate({"intent": "book", "service": "  ", "time": ""})

    assert (said.service, said.time) == (None, None)


def test_details_of_another_kind_of_day_are_dropped() -> None:
    said = Understanding.model_validate(
        {"intent": "book", "day": "tomorrow", "weekday": "friday", "day_of_month": 3}
    )

    assert (said.weekday, said.day_of_month) == (None, None)
