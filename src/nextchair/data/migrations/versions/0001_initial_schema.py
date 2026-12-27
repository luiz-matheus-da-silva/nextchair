"""Initial schema (design.md, section 5)."""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLES = (
    "appointment",
    "customer_profile",
    "working_hours",
    "professional_service",
    "professional",
    "service",
    "customer",
)


def upgrade() -> None:
    # Lets an exclusion constraint compare a UUID with "=" next to a range with "&&".
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.execute("""
        CREATE TABLE customer (
            id uuid PRIMARY KEY,
            name text CHECK (btrim(name) <> ''),
            created_at timestamptz NOT NULL
        )
    """)
    op.execute("""
        CREATE TABLE service (
            id uuid PRIMARY KEY,
            name text NOT NULL UNIQUE CHECK (btrim(name) <> ''),
            duration_minutes integer NOT NULL CHECK (duration_minutes > 0),
            price_cents integer NOT NULL CHECK (price_cents >= 0),
            currency text NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
            active boolean NOT NULL DEFAULT true
        )
    """)
    op.execute("""
        CREATE TABLE professional (
            id uuid PRIMARY KEY,
            name text NOT NULL UNIQUE CHECK (btrim(name) <> ''),
            active boolean NOT NULL DEFAULT true
        )
    """)
    op.execute("""
        CREATE TABLE professional_service (
            professional_id uuid NOT NULL REFERENCES professional ON DELETE CASCADE,
            service_id uuid NOT NULL REFERENCES service ON DELETE CASCADE,
            PRIMARY KEY (professional_id, service_id)
        )
    """)
    op.execute("""
        CREATE TABLE working_hours (
            professional_id uuid NOT NULL REFERENCES professional ON DELETE CASCADE,
            weekday smallint NOT NULL CHECK (weekday BETWEEN 0 AND 6),
            starts_at time NOT NULL,
            ends_at time NOT NULL CHECK (ends_at > starts_at),
            PRIMARY KEY (professional_id, weekday, starts_at)
        )
    """)
    # Customer data is erased with the customer (FR-45).
    op.execute("""
        CREATE TABLE customer_profile (
            customer_id uuid PRIMARY KEY REFERENCES customer ON DELETE CASCADE,
            usual_service_id uuid REFERENCES service,
            preferred_professional_id uuid REFERENCES professional,
            preferred_days smallint[] NOT NULL DEFAULT '{}'
                CHECK (preferred_days <@ ARRAY[0,1,2,3,4,5,6]::smallint[]),
            preferred_time text CHECK (preferred_time IN ('morning', 'afternoon', 'evening')),
            notes text,
            version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
            updated_at timestamptz NOT NULL
        )
    """)
    op.execute("""
        CREATE TABLE appointment (
            id uuid PRIMARY KEY,
            customer_id uuid NOT NULL REFERENCES customer ON DELETE CASCADE,
            professional_id uuid NOT NULL REFERENCES professional,
            service_id uuid NOT NULL REFERENCES service,
            period tstzrange NOT NULL
                CONSTRAINT period_is_half_open CHECK (
                    NOT isempty(period) AND NOT lower_inf(period) AND NOT upper_inf(period)
                    AND lower_inc(period) AND NOT upper_inc(period)
                ),
            status text NOT NULL CHECK (status IN ('booked', 'cancelled')),
            starts_at_local timestamp NOT NULL,
            timezone text NOT NULL,
            version integer NOT NULL DEFAULT 1 CHECK (version >= 1),
            idempotency_key text NOT NULL UNIQUE CHECK (btrim(idempotency_key) <> ''),
            created_at timestamptz NOT NULL,
            cancelled_at timestamptz,
            CONSTRAINT cancelled_at_matches_status
                CHECK ((status = 'cancelled') = (cancelled_at IS NOT NULL)),
            CONSTRAINT no_professional_overlap EXCLUDE USING gist
                (professional_id WITH =, period WITH &&) WHERE (status = 'booked'),
            CONSTRAINT no_customer_overlap EXCLUDE USING gist
                (customer_id WITH =, period WITH &&) WHERE (status = 'booked')
        )
    """)

    # The exclusion indexes hold booked rows only. A customer's full history, needed to
    # erase it (FR-45), would otherwise scan the whole table.
    op.execute("CREATE INDEX appointment_customer_id ON appointment (customer_id)")


def downgrade() -> None:
    for table in TABLES:
        op.execute(f"DROP TABLE {table}")
