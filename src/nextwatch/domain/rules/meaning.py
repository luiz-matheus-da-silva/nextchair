"""What of a title and of a request is compared by meaning (FR-105). Pure."""

from collections.abc import Collection

from nextwatch.domain.entities.title import Title

# The mood the model writes for "anything will do": it describes no film.
SURPRISE = "surprise me"
# The length the web chat already limits a message to.
MAX_WORDS = 500


def title_text(title: Title) -> str:
    """Description, genres and keywords. Never the synopsis (FR-71)."""
    parts = [
        title.description,
        ", ".join(sorted(title.genres)),
        ", ".join(sorted(title.keywords)),
    ]
    return ". ".join(part for part in parts if part)


def words_to_compare(message: str, topics: Collection[str], mood: str | None) -> str | None:
    """The user's own sentence, when it asked for more than filters can answer.

    The whole sentence finds more than the subjects taken from it (design.md, 4.3).
    """
    described = mood and mood.lower() != SURPRISE
    return message[:MAX_WORDS] if topics or described else None
