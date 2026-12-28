"""Table descriptions used by queries. The migrations define the real schema."""

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Integer,
    MetaData,
    SmallInteger,
    Table,
    Text,
    Time,
    Uuid,
)
from sqlalchemy.dialects.postgresql import ARRAY, TSTZRANGE

metadata = MetaData()

service = Table(
    "service",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("name", Text),
    Column("duration_minutes", Integer),
    Column("price_cents", Integer),
    Column("currency", Text),
    Column("active", Boolean),
)

professional = Table(
    "professional",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("name", Text),
    Column("active", Boolean),
)

professional_service = Table(
    "professional_service",
    metadata,
    Column("professional_id", Uuid, primary_key=True),
    Column("service_id", Uuid, primary_key=True),
)

working_hours = Table(
    "working_hours",
    metadata,
    Column("professional_id", Uuid, primary_key=True),
    Column("weekday", SmallInteger, primary_key=True),
    Column("starts_at", Time, primary_key=True),
    Column("ends_at", Time),
)

customer = Table(
    "customer",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("name", Text),
    Column("created_at", DateTime(timezone=True)),
)

customer_profile = Table(
    "customer_profile",
    metadata,
    Column("customer_id", Uuid, primary_key=True),
    Column("usual_service_id", Uuid),
    Column("preferred_professional_id", Uuid),
    Column("preferred_days", ARRAY(SmallInteger)),
    Column("preferred_time", Text),
    Column("notes", Text),
    Column("version", Integer),
    Column("updated_at", DateTime(timezone=True)),
)

customer_avoided_professional = Table(
    "customer_avoided_professional",
    metadata,
    Column("customer_id", Uuid, primary_key=True),
    Column("professional_id", Uuid, primary_key=True),
)

appointment = Table(
    "appointment",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("customer_id", Uuid),
    Column("professional_id", Uuid),
    Column("service_id", Uuid),
    Column("period", TSTZRANGE),
    Column("status", Text),
    Column("starts_at_local", DateTime),
    Column("timezone", Text),
    Column("version", Integer),
    Column("idempotency_key", Text),
    Column("created_at", DateTime(timezone=True)),
    Column("cancelled_at", DateTime(timezone=True)),
)
