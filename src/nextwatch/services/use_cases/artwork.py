"""Asks once for each title's images and keeps the answer (FR-70)."""

from nextwatch.domain.entities.title import Kind, Title
from nextwatch.services.ports.artwork import ArtSource
from nextwatch.services.ports.unit_of_work import UnitOfWorkFactory

# Saved in groups, so that stopping half way keeps what was already found.
BATCH = 50


def _can_be_asked(title: Title) -> bool:
    return bool(title.tmdb_id if title.kind is Kind.MOVIE else title.tvdb_id)


def fetch_artwork(source: ArtSource, unit_of_work: UnitOfWorkFactory) -> int:
    with unit_of_work() as uow:
        # None means never asked; "" means asked and there was nothing.
        missing = [t for t in uow.catalog.load() if t.poster is None and _can_be_asked(t)]
    # The titles people are likeliest to see get their images first.
    missing.sort(key=lambda t: -t.popularity)
    found = 0
    for start in range(0, len(missing), BATCH):
        art = {t.id: source.art(t) for t in missing[start : start + BATCH]}
        with unit_of_work() as uow:
            uow.catalog.save_art(art)
            uow.commit()
        found += sum(1 for images in art.values() if images.poster)
    return found
