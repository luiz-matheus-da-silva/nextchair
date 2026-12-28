"""Asks for each title's images, texts and offers, keeps the answer and renews it when old
(FR-70, FR-100)."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

from nextwatch.domain.entities.title import Kind, Title
from nextwatch.services.ports.artwork import Art, ArtSource
from nextwatch.services.ports.unit_of_work import UnitOfWorkFactory

# Saved in groups, so that stopping half way keeps what was already found.
BATCH = 50
# Requests at once: well inside what the source allows.
WORKERS = 8


def _can_be_asked(title: Title) -> bool:
    return bool(title.tmdb_id if title.kind is Kind.MOVIE else title.tvdb_id)


def _lost(title: Title, art: Art) -> bool:
    """An empty answer about a title that had one: the old data is better than none."""
    return bool(title.poster) and not art.poster and art.details is None


def fetch_artwork(source: ArtSource, unit_of_work: UnitOfWorkFactory, max_age: timedelta) -> int:
    with unit_of_work() as uow:
        stale = uow.catalog.older_than(max_age)
        # None means never asked; "" means asked and there was nothing.
        missing = [
            t
            for t in uow.catalog.load()
            if (t.poster is None or t.id in stale) and _can_be_asked(t)
        ]
    # The titles people are likeliest to see get their images first.
    missing.sort(key=lambda t: -t.popularity)
    found = 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for start in range(0, len(missing), BATCH):
            batch = missing[start : start + BATCH]
            art = dict(zip(batch, pool.map(source.art, batch), strict=True))
            with unit_of_work() as uow:
                uow.catalog.save_art({t.id: a for t, a in art.items() if not _lost(t, a)})
                uow.commit()
            found += sum(1 for images in art.values() if images.poster)
    return found
