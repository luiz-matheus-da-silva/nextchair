"""The index for the list of reviews (FR-90) and images from TMDB (FR-70, FR-91)."""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "CREATE INDEX ix_rating_reviews ON rating (user_id, updated_at DESC, title_id DESC) "
        "WHERE stars IS NOT NULL"
    )
    op.execute("ALTER TABLE person ADD COLUMN photo text")
    # The source of images and synopses changed, so every title is asked about again.
    op.execute("UPDATE title SET poster = NULL, backdrop = NULL, synopses = '{}'")


def downgrade() -> None:
    op.execute("DROP INDEX ix_rating_reviews")
    op.execute("ALTER TABLE person DROP COLUMN photo")
