"""Asks once for each missing poster and keeps the answer (FR-70)."""

from nextwatch.services.ports.posters import PosterSource
from nextwatch.services.ports.unit_of_work import UnitOfWorkFactory

# Saved in groups, so that stopping half way keeps what was already found.
BATCH = 50


def fetch_posters(source: PosterSource, unit_of_work: UnitOfWorkFactory) -> int:
    with unit_of_work() as uow:
        missing = [t for t in uow.catalog.load() if t.tmdb_id and not t.poster]
    found = 0
    for start in range(0, len(missing), BATCH):
        posters = {
            t.id: path
            for t in missing[start : start + BATCH]
            if t.tmdb_id and (path := source.poster_path(t.kind, t.tmdb_id))
        }
        with unit_of_work() as uow:
            uow.catalog.save_posters(posters)
            uow.commit()
        found += len(posters)
    return found
