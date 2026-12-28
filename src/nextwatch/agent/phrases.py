"""Short replies to a yes-or-no question. Code decides them, never a model."""

from nextwatch.services.use_cases.library import plain

YES = {"yes", "y", "yes please", "confirm", "yes erase everything"}
NO = {"no", "n", "no thanks", "cancel", "keep it"}


def normalized(text: str) -> str:
    return plain(text)
