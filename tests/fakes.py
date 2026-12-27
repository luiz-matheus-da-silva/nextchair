"""Test doubles shared by the test suite."""

from datetime import datetime


class FixedClock:
    def __init__(self, moment: datetime) -> None:
        self._moment = moment

    def now(self) -> datetime:
        return self._moment
