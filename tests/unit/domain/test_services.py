from dataclasses import replace

from catalogue import ALL, ORBIT
from nextwatch.domain.entities.offer import Offer, Way
from nextwatch.domain.entities.taste import Taste
from nextwatch.domain.rules.ranking import rank
from nextwatch.domain.rules.services import service_key
from nextwatch.domain.value_objects.wishes import Wishes


def test_one_service_however_it_is_written() -> None:
    names = ("prime", "Amazon Prime Video with Ads", "Amazon Prime Video")

    assert {service_key(n) for n in names} == {"amazon prime video"}


def test_only_what_the_service_includes_is_offered() -> None:
    included = replace(ORBIT, offers=(Offer("Netflix", Way.STREAM),))
    others = [replace(t, offers=(Offer("Netflix", Way.RENT),)) for t in ALL if t != ORBIT]

    found = rank([included, *others], Wishes(services=frozenset({"netflix"})), Taste())

    assert [t.id for t in found.titles] == [ORBIT.id] and found.relaxed is None


def test_a_subject_brings_a_title_forward() -> None:
    tagged = replace(ALL[-1], keywords=frozenset({"time travel"}))

    found = rank([*ALL[:-1], tagged], Wishes(topics=frozenset({"time travel"})), Taste())

    assert found.titles[0].id == tagged.id
