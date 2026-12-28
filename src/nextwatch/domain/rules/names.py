"""One way of comparing names. Pure."""

import re
import unicodedata


def plain(name: str) -> str:
    """Lower case, no accents or punctuation, no leading "the"."""
    text = unicodedata.normalize("NFKD", name.casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = " ".join(re.sub(r"[^a-z0-9 ]", " ", text).split())
    return text.removeprefix("the ")
