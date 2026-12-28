"""One model call reads the message; code checks every name it mentions."""

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from nextwatch.agent.graph.state import ConversationState, language_of
from nextwatch.agent.nodes.context import App
from nextwatch.agent.prompts.understand import build_understand_context, build_understand_prompt
from nextwatch.agent.replies import label
from nextwatch.agent.schemas.turn import Request
from nextwatch.agent.schemas.understanding import Intent, Understanding
from nextwatch.domain.entities.review import verdict_for
from nextwatch.domain.entities.taste import TasteChange
from nextwatch.domain.entities.title import Kind
from nextwatch.domain.rules.clean import model_words, visible
from nextwatch.domain.rules.meaning import words_to_compare
from nextwatch.domain.rules.services import service_key
from nextwatch.domain.value_objects.ids import PersonId, TitleId
from nextwatch.domain.value_objects.language import Language
from nextwatch.domain.value_objects.verdict import Verdict
from nextwatch.domain.value_objects.wishes import Wishes

# Enough to follow "and something older?" without sending the whole history.
RECENT_MESSAGES = 6
SENTENCE = 3
# No real message names more; a model's output is bounded before it is used.
MAX_PEOPLE = 10
MAX_TITLE = 120


class Understand:
    def __init__(self, app: App) -> None:
        self._app = app

    def __call__(self, state: ConversationState) -> dict[str, Any]:
        library = self._app.library
        listed = state.get("listed", ())
        shown = [label(t, language_of(state)) for i in listed if (t := library.get(i))]
        context = build_understand_context(shown, state.get("asking", ""), state.get("summary", ""))
        said = self._app.model.generate(
            [
                SystemMessage(build_understand_prompt(library.genres())),
                HumanMessage(context),
                *state["messages"][-RECENT_MESSAGES:],
            ],
            Understanding,
        )
        update: dict[str, Any] = {"request": self._checked(said, state)}
        # A word or two ("ok", "Dune") says nothing about the language one speaks.
        if said.language and len(state["messages"][-1].text.split()) >= SENTENCE:
            update["language"] = Language(said.language)
        return update

    def _checked(self, said: Understanding, state: ConversationState) -> Request:
        library = self._app.library
        allowed = set(library.genres())
        genres = frozenset(g.lower() for g in said.genres) & allowed
        unwanted = frozenset(g.lower() for g in said.not_genres) & allowed
        people = frozenset(p for name in said.people[:MAX_PEOPLE] if (p := library.person(name)))
        kind = Kind(said.kind) if said.kind else None
        title_id, matches, unknown = self._title(said, state)

        change = None
        if said.lasting or said.forget:
            # "A movie, please" is a wish. Only a statement about taste sets a preference.
            stated = said.intent is Intent.TASTE_CHANGE
            change = self._change(said, genres, unwanted, people, kind if stated else None)
        topics = frozenset(
            model_words(t, 40).lower() for t in said.topics[:MAX_PEOPLE] if t.strip()
        )
        mood = model_words(said.mood or "", 200) or None
        message = visible(state["messages"][-1].text)
        wishes = Wishes(
            kind=kind,
            genres=genres,
            not_genres=unwanted,
            year_from=said.year_from,
            year_to=said.year_to,
            people=people,
            original_language=said.original_language,
            services=frozenset(service_key(s) for s in said.services[:MAX_PEOPLE] if s.strip()),
            topics=topics,
            like_title=title_id if said.intent is Intent.RECOMMEND else None,
            mood=mood,
            words=words_to_compare(message, topics, mood),
        )
        return Request(
            intent=said.intent,
            wishes=wishes,
            title_id=title_id,
            matches=matches,
            unknown_title=unknown,
            verdict=verdict_for(said.stars)
            if said.stars
            else (Verdict(said.verdict) if said.verdict else None),
            stars=said.stars,
            review=visible(said.review) if said.review else None,
            watchlist=said.watchlist,
            change=change,
        )

    def _title(
        self, said: Understanding, state: ConversationState
    ) -> tuple[TitleId | None, tuple[TitleId, ...], str | None]:
        """The title meant: a position on screen, a name, or the one being talked about."""
        listed = state.get("listed", ())
        if said.reference and said.reference <= len(listed):
            return listed[said.reference - 1], (), None
        if said.title:
            found = self._app.library.find(said.title)
            if len(found) == 1:
                return found[0].id, (), None
            if found:
                return None, tuple(t.id for t in found), None
            # Echoed back in the reply, so it is cleaned like any other model words.
            return None, (), model_words(said.title, MAX_TITLE)
        if said.intent in (Intent.RATE, Intent.WATCHLIST, Intent.TITLE_INFO):
            return state.get("focus"), (), None
        return None, (), None

    def _change(
        self,
        said: Understanding,
        genres: frozenset[str],
        unwanted: frozenset[str],
        people: frozenset[PersonId],
        kind: Kind | None,
    ) -> TasteChange | None:
        if said.forget:
            change = TasteChange(
                forget_genres=genres | unwanted,
                forget_people=people,
                forget_kind=kind is not None,
                forget_note=not (genres or unwanted or people or kind),
            )
        else:
            change = TasteChange(
                like_genres=genres - unwanted,
                avoid_genres=unwanted,
                like_people=people,
                kind=kind,
                note=model_words(said.note or "", 200) or None,
            )
        return None if change == TasteChange() else change
