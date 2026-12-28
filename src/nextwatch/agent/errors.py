"""Failures of the conversation layer."""


class ModelUnavailable(Exception):
    """No configured model gave a usable answer (AC-09). Nothing has been written."""
