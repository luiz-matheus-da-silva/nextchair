"""Code retrieves the candidates, the model chooses among them, code checks the choice."""

from collections import Counter
from collections.abc import Sequence
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langgraph.runtime import Runtime

from nextwatch.agent.errors import ModelUnavailable
from nextwatch.agent.graph.state import ConversationState, Session, language_of
from nextwatch.agent.nodes.context import App
from nextwatch.agent.prompts.curate import build_curate_data, build_curate_prompt
from nextwatch.agent.prompts.languages import NAMES
from nextwatch.agent.replies import label, line, option, starters, taste_question, taste_summary
from nextwatch.agent.schemas.curation import Curation
from nextwatch.agent.schemas.turn import Command, Option, Request
from nextwatch.agent.schemas.understanding import Intent
from nextwatch.agent.texts import text
from nextwatch.domain.entities.taste import Taste
from nextwatch.domain.entities.title import Title
from nextwatch.domain.rules.clean import model_words
from nextwatch.domain.rules.for_you import Opinion, affinity
from nextwatch.domain.rules.ranking import Ranked, rank
from nextwatch.domain.value_objects.ids import UserId
from nextwatch.domain.value_objects.language import Language
from nextwatch.domain.value_objects.wishes import Wishes

PICKS = 3
MAX_REASON = 200
# Enough to show the user's voice without sending every review.
MAX_REVIEWS = 3
MAX_QUOTED = 200


class Recommend:
    def __init__(self, app: App) -> None:
        self._app = app

    def __call__(self, state: ConversationState, runtime: Runtime[Session]) -> dict[str, Any]:
        user_id = runtime.context.user_id
        request = state["request"]
        assert request, "routed here by a request"
        language = language_of(state)
        wishes = request.wishes
        if request.intent is Intent.MORE:
            wishes = state.get("wishes", Wishes()).merged(wishes)
        taste = self._app.memory.taste(user_id)
        ratings = self._app.memory.ratings(user_id)
        if self._knows_nothing(request, wishes, taste, ratings, state):
            return {
                "asking": "taste",
                "options": taste_question(language),
                "wishes": wishes,
                "messages": [AIMessage(text("ask_taste", language))],
            }
        shown = state.get("shown", ())
        titles = self._app.library.titles()
        reviews = self._app.memory.reviews(user_id)
        opinions = {
            i: Opinion(v, reviews[i].stars if i in reviews else None) for i, v in ratings.items()
        }
        excluded = {*ratings, *shown}
        meaning = self._app.meaning
        closeness = meaning.closeness(wishes.words or "") if meaning else None
        ranked = rank(titles, wishes, taste, excluded, affinity(titles, opinions), closeness)
        if not ranked.titles:
            return {
                "asking": "",
                "options": starters(language),
                "listed": (),
                "wishes": wishes,
                "messages": [AIMessage(text("nothing_left", language))],
            }
        picks = self._choose(user_id, state, ranked.titles, taste, wishes)
        listed = tuple(t.id for t, _ in picks)
        return {
            "asking": "",
            "wishes": wishes,
            "listed": listed,
            "cards": tuple((t.id, reason) for t, reason in picks),
            "shown": (*shown, *listed),
            "focus": None,
            "options": (
                *(Option(label(t, language), Command.DETAILS, t.id) for t, _ in picks),
                option("opt_more", language, Command.MORE),
            ),
            "messages": [AIMessage(self._reply(ranked, picks, language))],
        }

    def _knows_nothing(
        self,
        request: Request,
        wishes: Wishes,
        taste: Taste,
        ratings: object,
        state: ConversationState,
    ) -> bool:
        """Only a bare request from a new user is worth a question first (FR-25)."""
        if request.command is Command.SURPRISE or state.get("asking") == "taste":
            return False
        bare = not (
            wishes.genres
            or wishes.people
            or wishes.like_title
            or wishes.mood
            or wishes.original_language
            or wishes.services
            or wishes.topics
        )
        return bare and taste.is_empty and not ratings and not state.get("shown")

    def _relevant_reviews(
        self, user_id: UserId, candidates: Sequence[Title]
    ) -> list[dict[str, object]]:
        """The reviews of titles closest in genre to what is on offer (FR-36)."""
        offered = Counter(genre for t in candidates for genre in t.genres)
        reviewed = [
            (sum(offered[g] for g in t.genres), t, review)
            for title_id, review in self._app.memory.reviews(user_id).items()
            if (t := self._app.library.get(title_id))
        ]
        reviewed.sort(key=lambda r: (-r[0], r[1].name))
        return [
            {
                "title": t.name,
                "stars": review.stars,
                "praised": list(review.praised),
                "criticised": list(review.criticised),
                "text": review.text[:MAX_QUOTED],
            }
            for shared, t, review in reviewed[:MAX_REVIEWS]
            if shared
        ]

    def _choose(
        self,
        user_id: UserId,
        state: ConversationState,
        candidates: Sequence[Title],
        taste: Taste,
        wishes: Wishes,
    ) -> list[tuple[Title, str]]:
        system = build_curate_prompt(NAMES[language_of(state)])
        data = build_curate_data(
            state["messages"][-1].text,
            candidates,
            taste_summary(taste, self._app.library, language_of(state)),
            wishes.mood,
            self._relevant_reviews(user_id, candidates),
        )
        try:
            curation = self._app.model.generate(
                [SystemMessage(system), HumanMessage(data)], Curation
            )
        except ModelUnavailable:
            curation = Curation()
        picks: dict[int, str] = {}
        for pick in curation.picks:
            # A number outside the list would be an invented title (AC-01).
            if 1 <= pick.number <= len(candidates):
                picks.setdefault(pick.number, model_words(pick.reason, MAX_REASON))
        if not picks:
            # The best ranked, without a reason we cannot stand behind (AC-07).
            return [(title, "") for title in candidates[:PICKS]]
        return [(candidates[n - 1], reason) for n, reason in list(picks.items())[:PICKS]]

    def _reply(self, ranked: Ranked, picks: Sequence[tuple[Title, str]], language: Language) -> str:
        intro = text("suggest", language)
        if ranked.relaxed:
            intro = text("relaxed", language, what=text(ranked.relaxed, language))
        lines = [
            f"{number}. {line(title, language)}" + (f"\n   {reason}" if reason else "")
            for number, (title, reason) in enumerate(picks, start=1)
        ]
        return "\n".join([intro, *lines, text("after_list", language)])
