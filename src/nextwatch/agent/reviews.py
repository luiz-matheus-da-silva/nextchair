"""Saving a review, then letting the model read its text (FR-33, FR-35)."""

from collections.abc import Sequence
from dataclasses import replace

from langchain_core.messages import HumanMessage, SystemMessage

from nextwatch.agent.errors import ModelUnavailable
from nextwatch.agent.ports.model import ModelClient
from nextwatch.agent.prompts.languages import NAMES
from nextwatch.agent.prompts.read_review import build_read_review_prompt
from nextwatch.agent.schemas.review import ReviewReading
from nextwatch.domain.entities.review import MAX_ASPECT, MAX_ASPECTS, Review
from nextwatch.domain.rules.clean import model_words, visible
from nextwatch.domain.value_objects.ids import TitleId, UserId
from nextwatch.domain.value_objects.language import Language
from nextwatch.services.use_cases.memory import Memory


class Reviews:
    def __init__(self, memory: Memory, model: ModelClient) -> None:
        self._memory = memory
        self._model = model

    def save(
        self,
        user_id: UserId,
        title_id: TitleId,
        stars: int,
        text: str,
        language: Language = Language.EN,
    ) -> Review:
        text = visible(text).strip()
        previous = self._memory.reviews(user_id).get(title_id)
        review = Review(title_id=title_id, stars=stars, text=text)
        if previous and previous.text == text:
            # Only the stars changed: what was read in the text still holds.
            review = replace(previous, stars=stars)
        # Saved before the model is asked, so that a failure never loses what was written.
        self._memory.save_review(user_id, review)
        if not text or (previous and previous.text == text):
            return review
        try:
            reading = self._model.generate(
                [SystemMessage(build_read_review_prompt(NAMES[language])), HumanMessage(text)],
                ReviewReading,
            )
        except ModelUnavailable:
            return review
        review = replace(
            review, praised=_short(reading.praised), criticised=_short(reading.criticised)
        )
        self._memory.save_review(user_id, review)
        return review


def _short(aspects: Sequence[str]) -> tuple[str, ...]:
    """A model's output is bounded before it is stored or shown."""
    cleaned = (model_words(a, MAX_ASPECT) for a in aspects)
    return tuple(dict.fromkeys(a for a in cleaned if a))[:MAX_ASPECTS]
