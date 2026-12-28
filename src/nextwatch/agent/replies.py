"""Replies and options put together from the texts, in one language."""

from nextwatch.agent.schemas.turn import Command, Option
from nextwatch.agent.texts import genre, text
from nextwatch.domain.entities.taste import Taste, TasteChange
from nextwatch.domain.entities.title import Kind, Role, Title
from nextwatch.domain.value_objects.language import Language
from nextwatch.services.use_cases.library import Library

STARTER_COMMANDS = (
    ("opt_movie", Command.RECOMMEND_MOVIE),
    ("opt_series", Command.RECOMMEND_SERIES),
    ("opt_watchlist", Command.WATCHLIST),
    ("opt_taste", Command.TASTE),
)


def option(key: str, language: Language, command: Command, value: str | None = None) -> Option:
    return Option(text(key, language), command, value)


def starters(language: Language) -> tuple[Option, ...]:
    return tuple(option(key, language, command) for key, command in STARTER_COMMANDS)


def taste_question(language: Language) -> tuple[Option, ...]:
    genres = ("comedy", "thriller", "drama", "science fiction")
    return (
        *(Option(genre(g, language).capitalize(), Command.GENRE, g) for g in genres),
        option("opt_surprise", language, Command.SURPRISE),
    )


def erase_options(language: Language) -> tuple[Option, ...]:
    return (
        option("opt_yes_erase", language, Command.ERASE_YES),
        option("opt_keep", language, Command.ERASE_NO),
    )


def label(title: Title, language: Language) -> str:
    return f"{title.name_in(language)} ({title.year})"


def genres_of(title: Title, language: Language) -> str:
    return ", ".join(sorted(genre(g, language) for g in title.genres))


def line(title: Title, language: Language) -> str:
    kind = text(title.kind.value, language)
    return f"{label(title, language)}, {kind}: {genres_of(title, language)}"


def details(title: Title, language: Language) -> str:
    parts = [line(title, language)]
    directors = [c.name for c in title.credits if c.role is Role.DIRECTOR]
    cast = [c.name for c in title.credits if c.role is Role.ACTOR]
    if directors:
        parts.append(text("by", language, names=", ".join(directors)))
    if cast:
        parts.append(text("with", language, names=", ".join(cast)))
    synopsis = title.synopsis_in(language)
    if about := synopsis.text if synopsis else title.description_in(language):
        parts.append(about[0].upper() + about[1:])
    return "\n".join(parts)


def title_options(title: Title, language: Language, *, listed: bool) -> tuple[Option, ...]:
    watch = (
        option("opt_unwatch", language, Command.WATCH_REMOVE, title.id)
        if listed
        else option("opt_watch", language, Command.WATCH_ADD, title.id)
    )
    return (
        watch,
        option("opt_liked", language, Command.LIKED, title.id),
        option("opt_seen", language, Command.SEEN, title.id),
        option("opt_disliked", language, Command.DISLIKED, title.id),
        option("opt_similar", language, Command.SIMILAR, title.id),
    )


def _genres(names: frozenset[str], language: Language) -> str:
    return ", ".join(sorted(genre(g, language) for g in names))


def _kinds(kind: Kind, language: Language) -> str:
    return text("movies_plural" if kind is Kind.MOVIE else "series_plural", language)


def taste_summary(taste: Taste, library: Library, language: Language) -> str:
    lines = []
    if taste.kind_preference:
        lines.append(text("prefers", language, what=_kinds(taste.kind_preference, language)))
    if taste.liked_genres:
        lines.append(text("likes", language, what=_genres(taste.liked_genres, language)))
    if taste.avoided_genres:
        lines.append(text("avoids", language, what=_genres(taste.avoided_genres, language)))
    if taste.liked_people:
        names = sorted(library.person_name(p) for p in taste.liked_people)
        lines.append(text("favourites", language, what=", ".join(names)))
    if taste.note:
        lines.append(text("note", language, what=taste.note))
    return "\n".join(lines)


def noted(change: TasteChange, library: Library, language: Language) -> str:
    """Says what was saved, so that nothing is remembered silently (FR-42)."""
    parts = []
    if change.like_genres:
        parts.append(text("you_like", language, what=_genres(change.like_genres, language)))
    if change.avoid_genres:
        parts.append(text("you_avoid", language, what=_genres(change.avoid_genres, language)))
    if change.like_people:
        names = ", ".join(library.person_name(p) for p in change.like_people)
        parts.append(text("you_like", language, what=names))
    if change.kind:
        parts.append(text("you_prefer", language, what=_kinds(change.kind, language)))
    if change.note:
        parts.append(f'"{change.note}"')
    if change.forget_genres or change.forget_people or change.forget_kind or change.forget_note:
        forgotten = sorted(genre(g, language) for g in change.forget_genres)
        forgotten += [library.person_name(p) for p in change.forget_people]
        forgotten += [text("your_kind", language)] if change.forget_kind else []
        forgotten += [text("your_note", language)] if change.forget_note else []
        return text("forgotten", language, what=", ".join(forgotten))
    return text("noted", language, what="; ".join(parts))
