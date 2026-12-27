"""Errors raised by business rules."""


class DomainError(Exception):
    """Base class, so that callers can handle any broken rule."""


class ValidationFailed(DomainError):
    """A value that can never be valid."""


class InvalidTransition(DomainError):
    """A change that the current state does not allow."""
