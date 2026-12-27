from datetime import UTC, datetime, timedelta

from fakes import FixedClock
from nextchair.services.ports.clock import Clock, SystemClock


def test_system_clock_is_aware_utc() -> None:
    assert SystemClock().now().utcoffset() == timedelta(0)


def test_fixed_clock_replaces_system_clock() -> None:
    moment = datetime(2027, 1, 7, 23, 30, tzinfo=UTC)
    clock: Clock = FixedClock(moment)

    assert clock.now() == moment
