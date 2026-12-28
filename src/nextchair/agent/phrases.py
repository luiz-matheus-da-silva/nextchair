"""Short replies that code recognises by itself. A model must not guess what they mean."""

import re
import unicodedata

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


# Greetings and requests for help (FR-57). Only a message that is nothing else.
GREETINGS = {
    "hi",
    "hello",
    "hey",
    "hi there",
    "hello there",
    "good morning",
    "good afternoon",
    "good evening",
    "help",
    "start",
    "what can you do",
    "how can you help",
    "how can you help me",
    "ola",
    "oi",
    "bom dia",
    "boa tarde",
    "boa noite",
    "ajuda",
}


# No preference for the day or time (FR-58). "the first one" only when nothing is listed yet.
ANY_TIME = {
    "i don t know",
    "i dont know",
    "don t know",
    "dont know",
    "not sure",
    "i m not sure",
    "im not sure",
    "any",
    "any day",
    "any time",
    "anytime",
    "whenever",
    "you choose",
    "no preference",
    "the first one",
    "first one",
    "the soonest",
    "soonest",
    "as soon as possible",
    "asap",
    "next available",
    "what times do you have",
    "which days are free",
}


def normalized(text: str) -> str:
    """Lower case, letters without accents, single spaces."""
    plain = unicodedata.normalize("NFKD", text.casefold())
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z ]", " ", plain).split())
