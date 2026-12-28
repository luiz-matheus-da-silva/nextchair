"""NextWatch tables."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

USER = "user_id uuid NOT NULL REFERENCES app_user (id) ON DELETE CASCADE"
TITLE = "title_id text NOT NULL REFERENCES title (id) ON DELETE CASCADE"

STATEMENTS = (
    """CREATE TABLE app_user (
        id uuid PRIMARY KEY,
        name text NOT NULL CHECK (char_length(name) <= 80),
        created_at timestamptz NOT NULL)""",
    """CREATE TABLE title (
        id text PRIMARY KEY,
        kind text NOT NULL CHECK (kind IN ('movie', 'series')),
        name text NOT NULL,
        year integer NOT NULL,
        description text NOT NULL,
        popularity integer NOT NULL)""",
    f"CREATE TABLE title_genre ({TITLE}, genre text NOT NULL, PRIMARY KEY (title_id, genre))",
    "CREATE TABLE person (id text PRIMARY KEY, name text NOT NULL)",
    f"""CREATE TABLE title_person (
        {TITLE},
        person_id text NOT NULL REFERENCES person (id),
        role text NOT NULL CHECK (role IN ('director', 'actor')),
        position integer NOT NULL,
        PRIMARY KEY (title_id, person_id, role))""",
    f"""CREATE TABLE rating (
        {USER}, {TITLE},
        verdict text NOT NULL CHECK (verdict IN ('liked', 'disliked', 'seen')),
        updated_at timestamptz NOT NULL,
        PRIMARY KEY (user_id, title_id))""",
    f"""CREATE TABLE watchlist (
        {USER}, {TITLE}, added_at timestamptz NOT NULL, PRIMARY KEY (user_id, title_id))""",
    """CREATE TABLE taste (
        user_id uuid PRIMARY KEY REFERENCES app_user (id) ON DELETE CASCADE,
        kind_preference text CHECK (kind_preference IN ('movie', 'series')),
        note text CHECK (char_length(note) <= 200),
        updated_at timestamptz NOT NULL)""",
    f"""CREATE TABLE taste_genre (
        {USER}, genre text NOT NULL, liked integer NOT NULL CHECK (liked IN (0, 1)),
        PRIMARY KEY (user_id, genre))""",
    f"""CREATE TABLE taste_person (
        {USER}, person_id text NOT NULL REFERENCES person (id),
        PRIMARY KEY (user_id, person_id))""",
)


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    for table in (
        "taste_person",
        "taste_genre",
        "taste",
        "watchlist",
        "rating",
        "title_person",
        "person",
        "title_genre",
        "title",
        "app_user",
    ):
        op.execute(f"DROP TABLE {table}")
