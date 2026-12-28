"""Stops calling a provider that is down, so that customers do not wait for it (NFR-03)."""

from collections.abc import Callable

FAILURES_TO_OPEN = 2
PAUSE_SECONDS = 60.0


class CircuitBreaker:
    """Closed until failures in a row open it. After a pause, one trial call decides."""

    def __init__(self, now: Callable[[], float]) -> None:
        self._now = now
        self._failures = 0
        self._opened_at: float | None = None

    @property
    def allows_call(self) -> bool:
        return self._opened_at is None or self._now() - self._opened_at >= PAUSE_SECONDS

    def succeeded(self) -> None:
        self._failures, self._opened_at = 0, None

    def failed(self) -> None:
        self._failures += 1
        if self._failures >= FAILURES_TO_OPEN:
            self._opened_at = self._now()
