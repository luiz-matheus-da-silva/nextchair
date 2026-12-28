"""What text is allowed in from people and out from a model (FR-85, FR-87). Pure."""

import re
import unicodedata

# Control and format characters: terminal escapes, zero-width and direction marks, and the
# invisible "tag" letters that can carry instructions no person sees.
HIDDEN = frozenset({"Cc", "Cf", "Co", "Cs"})
KEPT = frozenset("\n\t")
MARKDOWN_LINK = re.compile(r"!?\[([^\]]*)\]\([^)]*\)")
ADDRESS = re.compile(r"(?:\b[a-z][a-z0-9+.-]*://|\bwww\.)\S+", re.IGNORECASE)


def visible(text: str) -> str:
    """The text as a person sees it."""
    return "".join(c for c in text if c in KEPT or unicodedata.category(c) not in HIDDEN)


def model_words(text: str, limit: int) -> str:
    """A model's words before they are stored or shown: one line, bounded, with no links.

    A model can be talked into writing an address. Nothing here needs one.
    """
    plain = ADDRESS.sub("", MARKDOWN_LINK.sub(r"\1", visible(text)))
    return " ".join(plain.split())[:limit].strip()
