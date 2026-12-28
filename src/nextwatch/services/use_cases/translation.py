"""A public review in the reader's language, translated once and kept (FR-103)."""

import hashlib

from nextwatch.domain.rules.clean import visible, without_markup
from nextwatch.domain.rules.pieces import pieces
from nextwatch.domain.value_objects.language import Language
from nextwatch.services.ports.translator import Translator
from nextwatch.services.ports.unit_of_work import UnitOfWorkFactory

PIECE_BYTES = 500


class ReviewTranslations:
    def __init__(self, unit_of_work: UnitOfWorkFactory, translator: Translator) -> None:
        self._unit_of_work = unit_of_work
        self._translator = translator

    def translate(self, text: str, language: Language) -> str:
        if language is Language.EN:
            return text
        # Keyed by the text itself: a review edited at the source is translated again.
        key = hashlib.sha256(text.encode()).hexdigest()
        with self._unit_of_work() as uow:
            kept = uow.catalog.translation(key, language)
        if kept is not None:
            return kept
        # Formatting marks come back garbled, so only the words are sent.
        paragraphs = pieces(without_markup(text), PIECE_BYTES)
        said = iter(self._translator.translate([p for ps in paragraphs for p in ps], language))
        translated = visible("\n".join(" ".join(next(said) for _ in ps) for ps in paragraphs))
        with self._unit_of_work() as uow:
            uow.catalog.save_translation(key, language, translated)
            uow.commit()
        return translated
