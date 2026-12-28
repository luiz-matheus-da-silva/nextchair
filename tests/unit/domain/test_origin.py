from dataclasses import replace

from catalogue import ALL, ORBIT
from nextwatch.domain.entities.taste import Taste
from nextwatch.domain.rules.ranking import rank
from nextwatch.domain.value_objects.wishes import Wishes


def test_only_titles_made_in_the_language_asked_for() -> None:
    catalogue = [replace(t, original_language="ja" if t == ORBIT else "en") for t in ALL]

    found = rank(catalogue, Wishes(original_language="ja"), Taste())

    assert [t.id for t in found.titles] == [ORBIT.id] and found.relaxed is None


def test_a_language_with_nothing_is_given_up_and_said() -> None:
    found = rank(ALL, Wishes(original_language="ko"), Taste())

    assert found.titles and found.relaxed == "the language"
