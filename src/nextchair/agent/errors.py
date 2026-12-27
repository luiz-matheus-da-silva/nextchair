"""Failures of the conversation layer."""


class ModelUnavailable(Exception):
    """No configured model gave a usable answer (AC-09). Nothing has been written."""

    user_message = "Sorry, I could not answer just now. Nothing was changed. Please try again."
