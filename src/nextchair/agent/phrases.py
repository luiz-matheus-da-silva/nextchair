"""Short replies that code recognises by itself. A model must not guess what they mean."""

import re

YES = {"yes", "y", "yes please", "yeah", "yep", "confirm", "yes book it", "yes confirm"}
NO = {"no", "n", "no thanks", "nope", "no thank you"}
# The customer did not follow the last answer (FR-55). Written as normalized() returns them.
CLARIFY = {
    "what",
    "why",
    "huh",
    "sorry",
    "pardon",
    "what do you mean",
    "why is that",
    "i don t understand",
    "i dont understand",
    "i didn t understand",
    "i didnt understand",
    "i didn t get that",
    "i didnt get that",
    "sorry i didn t get that",
    "sorry i didnt get that",
    "can you repeat",
    "can you repeat that",
    "say that again",
}


def normalized(text: str) -> str:
    """Lower case, letters only, single spaces."""
    return " ".join(re.sub(r"[^a-z ]", " ", text.casefold()).split())
