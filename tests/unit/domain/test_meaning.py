from dataclasses import replace

from catalogue import ALL, LAUGH, ORBIT, ORBIT_AGAIN, SCREAM
from nextwatch.domain.entities.taste import Taste
from nextwatch.domain.rules.meaning import title_text, words_to_compare
from nextwatch.domain.rules.ranking import rank
from nextwatch.domain.value_objects.wishes import Wishes


def test_a_title_is_described_without_its_synopsis() -> None:
    title = replace(ORBIT, keywords=frozenset({"space station", "isolation"}))

    assert title_text(title) == (
        "a science fiction title. drama, science fiction. isolation, space station"
    )


def test_only_a_subject_or_a_mood_makes_the_sentence_worth_comparing() -> None:
    assert words_to_compare("a comedy", (), None) is None
    assert words_to_compare("whatever", (), "surprise me") is None
    assert words_to_compare("lost in space", {"space"}, None) == "lost in space"
    assert words_to_compare("something slow", (), "slow") == "something slow"


def test_a_follow_up_keeps_what_was_asked_about() -> None:
    first = Wishes(words="a film about grief")

    assert first.merged(Wishes(year_to=1989)).words == "a film about grief"
    assert first.merged(Wishes(words="about war")).words == "about war"


def test_a_title_closer_in_meaning_rises() -> None:
    closeness = {t.id: 0.2 for t in ALL} | {ORBIT_AGAIN.id: 0.9}

    ranked = rank(ALL, Wishes(), Taste(), closeness=closeness)

    assert ranked.titles[0] == ORBIT_AGAIN


def test_meaning_never_brings_back_what_the_filters_exclude() -> None:
    closeness = {SCREAM.id: 1.0, LAUGH.id: 0.1}
    wishes = Wishes(not_genres=frozenset({"horror"}))

    ranked = rank(ALL, wishes, Taste(), excluded={ORBIT.id}, closeness=closeness)

    assert SCREAM not in ranked.titles
    assert ORBIT not in ranked.titles


def test_without_vectors_the_order_is_the_same() -> None:
    wishes = Wishes(genres=frozenset({"thriller"}))

    assert rank(ALL, wishes, Taste(), closeness={}) == rank(ALL, wishes, Taste())
