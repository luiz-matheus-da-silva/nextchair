"""Every fixed sentence the assistant writes, and the options that go with them."""

from nextwatch.agent.schemas.turn import Command, Option
from nextwatch.domain.entities.taste import Taste, TasteChange
from nextwatch.domain.entities.title import Role, Title
from nextwatch.services.use_cases.library import Library

WELCOME = (
    "I recommend movies and series, and remember what you like.\n"
    'Tell me what you feel like, such as "a funny series from the 2000s" or "something like Alien".'
)
OFF_TOPIC = "I can only help with movies and series."
UNCLEAR = "I am not sure what you meant."
ASK_TASTE = "What are you in the mood for? Pick one, or tell me in your own words."
NOTHING_LEFT = "I have nothing new that fits. Try changing what you are looking for."
WHICH_TITLE = "Which title do you mean?"
EMPTY_WATCHLIST = "Your watchlist is empty."
CONFIRM_ERASE = (
    "This erases your taste, ratings, watchlist and this conversation's context. "
    "It cannot be undone. Erase everything?"
)
ERASED = "Done. I have erased what I knew about you."
KEPT = "Nothing was erased."
ALREADY_KNOWN = "That is already what I have."
NOTHING_KNOWN = "I have nothing saved about you yet."
UNDONE = "Undone."
EXPIRED = "It has been a while, so I dropped that question. Nothing was erased."
AFTER_LIST = "Pick a title for details, or tell me what to change."

STARTERS = (
    Option("Recommend a movie", Command.RECOMMEND_MOVIE),
    Option("Recommend a series", Command.RECOMMEND_SERIES),
    Option("My watchlist", Command.WATCHLIST),
    Option("What you know about me", Command.TASTE),
)
TASTE_QUESTION = (
    Option("Comedy", Command.GENRE, "comedy"),
    Option("Thriller", Command.GENRE, "thriller"),
    Option("Drama", Command.GENRE, "drama"),
    Option("Science fiction", Command.GENRE, "science fiction"),
    Option("Surprise me", Command.SURPRISE),
)
ERASE_OPTIONS = (
    Option("Yes, erase everything", Command.ERASE_YES),
    Option("Keep it", Command.ERASE_NO),
)


def label(title: Title) -> str:
    return f"{title.name} ({title.year})"


def line(title: Title) -> str:
    return f"{label(title)}, {title.kind.value}: {', '.join(sorted(title.genres))}"


def details(title: Title) -> str:
    parts = [line(title)]
    directors = [c.name for c in title.credits if c.role is Role.DIRECTOR]
    cast = [c.name for c in title.credits if c.role is Role.ACTOR]
    if directors:
        parts.append(f"By {', '.join(directors)}")
    if cast:
        parts.append(f"With {', '.join(cast)}")
    if title.description:
        parts.append(title.description[0].upper() + title.description[1:])
    return "\n".join(parts)


def title_options(title: Title, *, listed: bool) -> tuple[Option, ...]:
    watch = (
        Option("Remove from watchlist", Command.WATCH_REMOVE, title.id)
        if listed
        else Option("Add to watchlist", Command.WATCH_ADD, title.id)
    )
    return (
        watch,
        Option("I liked it", Command.LIKED, title.id),
        Option("I have seen it", Command.SEEN, title.id),
        Option("Not for me", Command.DISLIKED, title.id),
        Option("More like this", Command.SIMILAR, title.id),
    )


def taste_summary(taste: Taste, library: Library) -> str:
    lines = []
    if taste.kind_preference:
        lines.append(f"Prefers: {'movies' if taste.kind_preference == 'movie' else 'series'}")
    if taste.liked_genres:
        lines.append(f"Likes: {', '.join(sorted(taste.liked_genres))}")
    if taste.avoided_genres:
        lines.append(f"Avoids: {', '.join(sorted(taste.avoided_genres))}")
    if taste.liked_people:
        names = sorted(library.person_name(p) for p in taste.liked_people)
        lines.append(f"Favourite people: {', '.join(names)}")
    if taste.note:
        lines.append(f"Note: {taste.note}")
    return "\n".join(lines)


def noted(change: TasteChange, library: Library) -> str:
    """Says what was saved, so that nothing is remembered silently (FR-42)."""
    parts = []
    if change.like_genres:
        parts.append(f"you like {', '.join(sorted(change.like_genres))}")
    if change.avoid_genres:
        parts.append(f"you avoid {', '.join(sorted(change.avoid_genres))}")
    if change.like_people:
        parts.append(f"you like {', '.join(library.person_name(p) for p in change.like_people)}")
    if change.kind:
        parts.append(f"you prefer {'movies' if change.kind == 'movie' else 'series'}")
    if change.note:
        parts.append(f'"{change.note}"')
    if change.forget_genres or change.forget_people or change.forget_kind or change.forget_note:
        forgotten = sorted(change.forget_genres)
        forgotten += [library.person_name(p) for p in change.forget_people]
        forgotten += ["your preference for movies or series"] if change.forget_kind else []
        forgotten += ["your note"] if change.forget_note else []
        return f"Forgotten: {', '.join(forgotten)}."
    return f"Noted: {'; '.join(parts)}."
