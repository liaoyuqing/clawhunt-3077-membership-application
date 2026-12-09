"""Engine and session wiring; the schema comes from MEMBERSHIP_DB_SCHEMA."""

from __future__ import annotations

from collections.abc import Iterator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import database_url_from_env, schema_from_env


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    schema = schema_from_env()
    connect_args = {}
    if schema != "public":
        connect_args["options"] = f"-csearch_path={schema},public"
    return create_engine(
        database_url_from_env(), pool_pre_ping=True, future=True, connect_args=connect_args
    )


@lru_cache(maxsize=1)
def get_sessionmaker() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), expire_on_commit=False, autoflush=False)


def get_session() -> Iterator[Session]:
    with get_sessionmaker()() as session:
        yield session
