"""Rules that need stored data or the current time to be checked."""

from nextchair.domain.errors import DomainError
from nextchair.domain.rules.availability import Offer


class CustomerNotFound(DomainError):
    pass


class AppointmentNotFound(DomainError):
    """Also raised for another customer's appointment, so that its existence stays private."""


class PastBooking(DomainError):
    """FR-35."""


class TooLateToChange(DomainError):
    """FR-34: the customer has to call the shop."""


class AppointmentLimitReached(DomainError):
    """FR-36."""


class CustomerAlreadyBooked(DomainError):
    """FR-36: the customer has another appointment at that time."""


class ConcurrencyConflict(DomainError):
    """NFR-11: the appointment changed after it was read."""


class IdempotencyKeyReused(DomainError):
    """NFR-04: one confirmation key stands for one booking only."""


class SlotUnavailable(DomainError):
    def __init__(self, alternatives: tuple[Offer, ...] = ()) -> None:
        super().__init__("the slot is not available")
        self.alternatives = alternatives


class SlotTaken(SlotUnavailable):
    """Someone else got the slot between the check and the write (AC-01)."""
