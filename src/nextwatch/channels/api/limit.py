"""How often the model may be asked (FR-88). Kept in memory: there is one server process."""

import math
from collections import defaultdict, deque
from collections.abc import Callable
from threading import Lock
from time import monotonic

from fastapi import HTTPException

WINDOW = 60.0
PER_ACCOUNT = 20
# Accounts cost nothing to create, so there is also a ceiling for everyone together.
OVERALL = 60


class RateLimit:
    def __init__(self, clock: Callable[[], float] = monotonic) -> None:
        self._clock = clock
        self._calls: defaultdict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def spend(self, account: str) -> None:
        with self._lock:
            now = self._clock()
            for key, most in ((account, PER_ACCOUNT), ("", OVERALL)):
                calls = self._calls[key]
                while calls and now - calls[0] >= WINDOW:
                    calls.popleft()
                if len(calls) >= most:
                    wait = math.ceil(WINDOW - (now - calls[0]))
                    raise HTTPException(
                        429, "Too many requests. Wait a moment.", {"Retry-After": str(wait)}
                    )
            self._calls[account].append(now)
            self._calls[""].append(now)
