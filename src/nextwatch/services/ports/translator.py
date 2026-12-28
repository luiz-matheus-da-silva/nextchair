from collections.abc import Sequence
from typing import Protocol

from nextwatch.domain.value_objects.language import Language


class TranslationFailed(Exception):
    """The translator did not answer."""


class TranslationQuota(TranslationFailed):
    """The translator will answer no more today."""


class Translator(Protocol):
    def translate(self, pieces: Sequence[str], language: Language) -> Sequence[str]:
        """From English. One answer for each piece; TranslationFailed when it cannot."""
        ...
