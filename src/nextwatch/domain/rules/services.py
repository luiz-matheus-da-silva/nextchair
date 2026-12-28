"""Streaming services as people name them (FR-97). Pure."""

import re

from nextwatch.domain.rules.names import plain

# The same service sold with adverts, or through another one's shop.
VARIANT = re.compile(r"\s+(standard with ads|basic with ads|with ads|(amazon|apple tv) channel)$")
# What people call it, against what it is listed as.
ALIASES = {
    "prime": "amazon prime video",
    "prime video": "amazon prime video",
    "amazon": "amazon prime video",
    "amazon prime": "amazon prime video",
    "disney": "disney plus",
    "max": "hbo max",
    "hbo": "hbo max",
    "apple": "apple tv",
    "globo": "globoplay",
}


def service_key(name: str) -> str:
    """One key for every way of writing a service."""
    key = VARIANT.sub("", plain(name))
    return ALIASES.get(key, key)
