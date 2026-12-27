"""Table descriptions used by queries. The migrations define the real schema."""

from sqlalchemy import Boolean, Column, Integer, MetaData, SmallInteger, Table, Text, Time, Uuid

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
