"""Asks once for each title's images and texts, and keeps the answer (FR-70)."""

from concurrent.futures import ThreadPoolExecutor

from nextwatch.domain.entities.title import Kind, Title
from nextwatch.services.ports.artwork import ArtSource
from nextwatch.services.ports.unit_of_work import UnitOfWorkFactory

# Saved in groups, so that stopping half way keeps what was already found.
BATCH = 50
# Requests at once: well inside what the source allows.
WORKERS = 8


def _can_be_asked(title: Title) -> bool:
    return bool(title.tmdb_id if title.kind is Kind.MOVIE else title.tvdb_id)


def fetch_artwork(source: ArtSource, unit_of_work: UnitOfWorkFactory) -> int:
    with unit_of_work() as uow:
        # None means never asked; "" means asked and there was nothing.
        missing = [t for t in uow.catalog.load() if t.poster is None and _can_be_asked(t)]
    # The titles people are likeliest to see get their images first.
    missing.sort(key=lambda t: -t.popularity)
    found = 0
    with ThreadPoolExecutor(WORKERS) as pool:
        for start in range(0, len(missing), BATCH):
            batch = missing[start : start + BATCH]
            art = dict(zip(batch, pool.map(source.art, batch), strict=True))
            with unit_of_work() as uow:
                uow.catalog.save_art({t.id: a for t, a in art.items()})
                uow.commit()
            found += sum(1 for images in art.values() if images.poster)
    return found
