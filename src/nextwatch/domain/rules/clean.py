"""What text is allowed in from people and out from a model (FR-85, FR-87). Pure."""

import html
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


# Markers in pairs only: a lone asterisk or underscore is part of what someone wrote.
_MARKUP = (
    (re.compile(r"<[^<>\n]{1,80}>"), ""),
    (re.compile(r"\[([^\]\n]*)\]\([^()\s]*\)"), r"\1"),
    (re.compile(r"(?m)^\s{0,3}(#{1,6}|>)\s+"), ""),
    (re.compile(r"(\*{1,3}|~~)(?=\S)(.+?)(?<=\S)\1"), r"\2"),
    (re.compile(r"(?<!\w)(_{1,3})(?=\S)(.+?)(?<=\S)\1(?!\w)"), r"\2"),
)


def without_markup(text: str) -> str:
    """Text written with Markdown or HTML marks, as it reads."""
    for mark, kept in _MARKUP:
        text = mark.sub(kept, text)
    return text


def markup_only(text: str) -> str:
    """HTML emphasis written the Markdown way, and no other tag."""
    text = re.sub(r"</?(?:em|i)>", "*", text)
    text = re.sub(r"</?(?:strong|b)>", "**", text)
    # Shown as text, never as HTML, so entities can safely become their characters.
    return html.unescape(re.sub(r"</?[a-zA-Z][^<>\n]{0,80}>", "", text))
