"""FR-103: long texts are cut, failures retried, the daily allowance respected."""

import urllib.error
from typing import Any

import pytest

from nextwatch.data.mymemory import MyMemory
from nextwatch.domain.rules.pieces import pieces
from nextwatch.domain.value_objects.language import Language
from nextwatch.services.ports.translator import TranslationFailed, TranslationQuota


def ok(text: str) -> dict[str, Any]:
    return {"responseStatus": 200, "responseData": {"translatedText": text}}


def test_a_text_is_cut_after_sentences_and_keeps_its_paragraphs() -> None:
    cut = pieces("One two. Three four.\n\nFive " + "x" * 25, 10)

    assert cut == [["One two.", "Three", "four."], [], ["Five", "x" * 10, "x" * 10, "x" * 5]]
    assert all(len(p.encode()) <= 10 for paragraph in cut for p in paragraph)


def test_a_passing_failure_is_tried_again() -> None:
    answers: list[Any] = [OSError(), ok("Ol&#225;")]

    def get(url: str) -> dict[str, Any]:
        answer = answers.pop(0)
        if isinstance(answer, Exception):
            raise answer
        found: dict[str, Any] = answer
        return found

    assert MyMemory(get, lambda _: None).translate(["Hello"], Language.PT) == ("Olá",)


def test_it_gives_up_after_three_attempts() -> None:
    asked: list[str] = []

    def get(url: str) -> dict[str, Any]:
        asked.append(url)
        raise urllib.error.URLError("down")

    with pytest.raises(TranslationFailed):
        MyMemory(get, lambda _: None).translate(["Hello"], Language.ES)
    assert len(asked) == 3


def test_a_spent_allowance_is_not_asked_again() -> None:
    asked: list[str] = []

    def get(url: str) -> dict[str, Any]:
        asked.append(url)
        return ok("MYMEMORY WARNING: YOU USED ALL AVAILABLE FREE TRANSLATIONS")

    with pytest.raises(TranslationQuota):
        MyMemory(get, lambda _: None).translate(["Hello"], Language.PT)
    assert len(asked) == 1
