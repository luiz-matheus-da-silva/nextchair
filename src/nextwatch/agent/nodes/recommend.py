"""Code retrieves the candidates, the model chooses among them, code checks the choice."""

from collections import Counter
from collections.abc import Sequence
from typing import Any

from langchain_core.messages import AIMessage, SystemMessage
from langgraph.runtime import Runtime

from nextwatch.agent.errors import ModelUnavailable
from nextwatch.agent.graph.state import ConversationState, Session
from nextwatch.agent.nodes.context import App
from nextwatch.agent.prompts.curate import build_curate_prompt
from nextwatch.agent.replies import (
    AFTER_LIST,
    ASK_TASTE,
    NOTHING_LEFT,
    STARTERS,
    TASTE_QUESTION,
    label,
    line,
    taste_summary,
)
from nextwatch.agent.schemas.curation import Curation
from nextwatch.agent.schemas.turn import Command, Option, Request
from nextwatch.agent.schemas.understanding import Intent
from nextwatch.domain.entities.taste import Taste
from nextwatch.domain.entities.title import Title
from nextwatch.domain.rules.for_you import Opinion, affinity
from nextwatch.domain.rules.ranking import Ranked, rank
from nextwatch.domain.value_objects.ids import UserId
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
        wishes = request.wishes
        if request.intent is Intent.MORE:
            wishes = state.get("wishes", Wishes()).merged(wishes)
        taste = self._app.memory.taste(user_id)
        ratings = self._app.memory.ratings(user_id)
        if self._knows_nothing(request, wishes, taste, ratings, state):
            return {
                "asking": "taste",
                "options": TASTE_QUESTION,
                "wishes": wishes,
                "messages": [AIMessage(ASK_TASTE)],
            }
        shown = state.get("shown", ())
        titles = self._app.library.titles()
        reviews = self._app.memory.reviews(user_id)
        opinions = {
            i: Opinion(v, reviews[i].stars if i in reviews else None) for i, v in ratings.items()
        }
        excluded = {*ratings, *shown}
        ranked = rank(titles, wishes, taste, excluded, affinity(titles, opinions))
        if not ranked.titles:
            return {
                "asking": "",
                "options": STARTERS,
                "listed": (),
                "wishes": wishes,
                "messages": [AIMessage(NOTHING_LEFT)],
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
                *(Option(label(t), Command.DETAILS, t.id) for t, _ in picks),
                Option("Something else", Command.MORE),
            ),
            "messages": [AIMessage(self._reply(ranked, picks))],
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
        bare = not (wishes.genres or wishes.people or wishes.like_title or wishes.mood)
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
        system = build_curate_prompt(
            candidates,
            taste_summary(taste, self._app.library),
            wishes.mood,
            self._relevant_reviews(user_id, candidates),
        )
        try:
            curation = self._app.model.generate(
                [SystemMessage(system), state["messages"][-1]], Curation
            )
        except ModelUnavailable:
            curation = Curation()
        picks: dict[int, str] = {}
        for pick in curation.picks:
            # A number outside the list would be an invented title (AC-01).
            if 1 <= pick.number <= len(candidates):
                picks.setdefault(pick.number, " ".join(pick.reason.split())[:MAX_REASON])
        if not picks:
            # The best ranked, without a reason we cannot stand behind (AC-07).
            return [(title, "") for title in candidates[:PICKS]]
        return [(candidates[n - 1], reason) for n, reason in list(picks.items())[:PICKS]]

    def _reply(self, ranked: Ranked, picks: Sequence[tuple[Title, str]]) -> str:
        intro = "Here is what I suggest:"
        if ranked.relaxed:
            intro = f"Nothing fits everything, so I set aside {ranked.relaxed}. The closest:"
        lines = [
            f"{number}. {line(title)}" + (f"\n   {reason}" if reason else "")
            for number, (title, reason) in enumerate(picks, start=1)
        ]
        return "\n".join([intro, *lines, AFTER_LIST])
