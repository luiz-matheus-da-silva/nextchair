"""Table definitions used by the repositories. The migrations create them."""

from pgvector.sqlalchemy import Vector
from sqlalchemy import Column, DateTime, Float, Integer, MetaData, Table, Text, Uuid, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB

metadata = MetaData()

app_user = Table(
    "app_user",
    metadata,
    Column("id", Uuid, primary_key=True),
    Column("name", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
    Column("language", Text, nullable=False, server_default="en"),
)
title = Table(
    "title",
    metadata,
    Column("id", Text, primary_key=True),
    Column("kind", Text, nullable=False),
    Column("name", Text, nullable=False),
    Column("year", Integer, nullable=False),
    Column("description", Text, nullable=False),
    Column("popularity", Integer, nullable=False),
    Column("tmdb_id", Integer),
    Column("poster", Text),
    Column("tvdb_id", Integer),
    Column("backdrop", Text),
    Column("name_es", Text),
    Column("name_pt", Text),
    Column("description_es", Text),
    Column("description_pt", Text),
    Column("synopses", JSONB, nullable=False, server_default="{}"),
    Column("credits", JSONB, nullable=False, server_default="[]"),
    Column("score", Float),
    Column("original_language", Text),
    Column("votes", Integer, nullable=False, server_default="0"),
)
title_genre = Table(
    "title_genre",
    metadata,
    Column("title_id", Text, primary_key=True),
    Column("genre", Text, primary_key=True),
)
person = Table(
    "person",
    metadata,
    Column("id", Text, primary_key=True),
    Column("name", Text, nullable=False),
)
title_person = Table(
    "title_person",
    metadata,
    Column("title_id", Text, primary_key=True),
    Column("person_id", Text, primary_key=True),
    Column("role", Text, primary_key=True),
    Column("position", Integer, nullable=False),
)
rating = Table(
    "rating",
    metadata,
    Column("user_id", Uuid, primary_key=True),
    Column("title_id", Text, primary_key=True),
    Column("verdict", Text, nullable=False),
    Column("updated_at", DateTime(timezone=True), nullable=False),
    Column("stars", Integer),
    Column("review", Text),
    Column("praised", ARRAY(Text), nullable=False, server_default="{}"),
    Column("criticised", ARRAY(Text), nullable=False, server_default="{}"),
)
watchlist = Table(
    "watchlist",
    metadata,
    Column("user_id", Uuid, primary_key=True),
    Column("title_id", Text, primary_key=True),
    Column("added_at", DateTime(timezone=True), nullable=False),
)
taste = Table(
    "taste",
    metadata,
    Column("user_id", Uuid, primary_key=True),
    Column("kind_preference", Text),
    Column("note", Text),
    Column("updated_at", DateTime(timezone=True), nullable=False),
)
taste_genre = Table(
    "taste_genre",
    metadata,
    Column("user_id", Uuid, primary_key=True),
    Column("genre", Text, primary_key=True),
    Column("liked", Integer, nullable=False),
)
taste_person = Table(
    "taste_person",
    metadata,
    Column("user_id", Uuid, primary_key=True),
    Column("person_id", Text, primary_key=True),
)
review_translation = Table(
    "review_translation",
    metadata,
    Column("text_hash", Text, primary_key=True),
    Column("language", Text, primary_key=True),
    Column("translated", Text, nullable=False),
    Column("created_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)
title_source = Table(
    "title_source",
    metadata,
    Column("title_id", Text, primary_key=True),
    Column("data", JSONB, nullable=False),
    Column("fetched_at", DateTime(timezone=True), server_default=func.now(), nullable=False),
)
title_embedding = Table(
    "title_embedding",
    metadata,
    Column("title_id", Text, primary_key=True),
    Column("model", Text, primary_key=True),
    Column("text_hash", Text, nullable=False),
    Column("embedding", Vector(), nullable=False),
)
