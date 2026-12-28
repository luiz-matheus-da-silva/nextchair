"""A time limit that holds even when a library's own timeout does not (NFR-03)."""

from collections.abc import Callable
from queue import Empty, Queue
from threading import Thread


def within[T](seconds: float, call: Callable[[], T]) -> T:
    """Return the result of the call, or raise TimeoutError and stop waiting for it."""
    outcome: Queue[tuple[T | None, Exception | None]] = Queue(maxsize=1)

    def run() -> None:
        try:
            outcome.put((call(), None))
        except Exception as error:  # Handed to the caller's thread.
            outcome.put((None, error))

    # A thread cannot be stopped. As a daemon it never keeps the program from closing.
    Thread(target=run, daemon=True).start()
    try:
        result, error = outcome.get(timeout=seconds)
    except Empty:
        raise TimeoutError from None
    if error:
        raise error
    return result  # type: ignore[return-value]
