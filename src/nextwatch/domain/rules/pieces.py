"""Cutting a long text for a service that takes only so much at once. Pure."""

import re


def pieces(text: str, limit: int) -> list[list[str]]:
    """Each paragraph as parts of at most `limit` bytes, cut after a sentence where possible."""
    return [_parts(paragraph, limit) for paragraph in text.split("\n")]


def _parts(paragraph: str, limit: int) -> list[str]:
    parts: list[str] = []
    for sentence in re.split(r"(?<=[.!?])\s+", paragraph.strip()):
        for word in [sentence] if _size(sentence) <= limit else sentence.split():
            # A single run with no spaces, longer than the limit, is cut where it falls.
            while _size(word) > limit:
                head = word.encode()[:limit].decode(errors="ignore")
                parts.append(head)
                word = word[len(head) :]
            if parts and _size(f"{parts[-1]} {word}") <= limit:
                parts[-1] = f"{parts[-1]} {word}"
            elif word:
                parts.append(word)
    return parts


def _size(text: str) -> int:
    return len(text.encode())
