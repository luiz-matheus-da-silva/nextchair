from datetime import date

import pytest

from nextchair.domain.rules.dates import DateKind, DateReference, resolve_date
from nextchair.domain.value_objects.schedule import Weekday

THURSDAY = date(2027, 1, 7)


@pytest.mark.parametrize(
    ("reference", "expected"),
    [
        (DateReference(DateKind.TODAY), date(2027, 1, 7)),
        (DateReference(DateKind.TOMORROW), date(2027, 1, 8)),
        (DateReference(DateKind.DAY_AFTER_TOMORROW), date(2027, 1, 9)),
        (DateReference(DateKind.WEEKDAY, weekday=Weekday.FRIDAY), date(2027, 1, 8)),
        (DateReference(DateKind.WEEKDAY, weekday=Weekday.THURSDAY), date(2027, 1, 7)),
        (DateReference(DateKind.NEXT_WEEKDAY, weekday=Weekday.THURSDAY), date(2027, 1, 14)),
        (DateReference(DateKind.CALENDAR, day=20), date(2027, 1, 20)),
        (DateReference(DateKind.CALENDAR, day=5), date(2027, 2, 5)),
        (DateReference(DateKind.CALENDAR, day=5, month=1), date(2028, 1, 5)),
        (DateReference(DateKind.CALENDAR, day=31), date(2027, 1, 31)),
    ],
)
def test_resolves_from_the_shop_date(reference: DateReference, expected: date) -> None:
    assert resolve_date(reference, THURSDAY) == expected


@pytest.mark.parametrize(
    "reference",
    [
        DateReference(DateKind.CALENDAR, day=30, month=2),
        DateReference(DateKind.CALENDAR),
        DateReference(DateKind.WEEKDAY),
    ],
)
def test_impossible_or_incomplete_date_is_unknown(reference: DateReference) -> None:
    assert resolve_date(reference, THURSDAY) is None
