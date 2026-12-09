"""PostgreSQL 16 fixtures: a throw-away schema built by the Alembic migration."""

from __future__ import annotations

import os
import uuid
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from cryptography.fernet import Fernet
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

REPO_ROOT = Path(__file__).resolve().parents[1]

TEST_SCHEMA = "clawhunt_3077_test"
MIGRATION_SCHEMA = "clawhunt_3077_mig"

DATABASE_URL = os.environ.get("MEMBERSHIP_DATABASE_URL", "").strip()
if not DATABASE_URL:
    pytest.exit(
        "MEMBERSHIP_DATABASE_URL is required (PostgreSQL 16); see README section 2",
        returncode=2,
    )

# Throw-away keys for this test run only; never reused outside pytest.
# setdefault keeps a caller-supplied ring and lets a bare checkout run the
# suite with only MEMBERSHIP_DATABASE_URL set.
os.environ.setdefault("MEMBERSHIP_FIELD_KEY", Fernet.generate_key().decode("ascii"))
os.environ.setdefault("MEMBERSHIP_HASH_KEY", uuid.uuid4().hex + uuid.uuid4().hex)
os.environ["MEMBERSHIP_DB_SCHEMA"] = TEST_SCHEMA

os.environ.setdefault("MEMBERSHIP_DB_ECHO", "0")


def alembic_config() -> Config:
    config = Config(str(REPO_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(REPO_ROOT / "alembic"))
    return config


def run_migrations(schema: str) -> None:
    previous = os.environ.get("MEMBERSHIP_DB_SCHEMA", "public")
    os.environ["MEMBERSHIP_DB_SCHEMA"] = schema
    try:
        command.upgrade(alembic_config(), "head")
    finally:
        os.environ["MEMBERSHIP_DB_SCHEMA"] = previous


def _schema_engine():
    return create_engine(DATABASE_URL, future=True)


@pytest.fixture(scope="session", autouse=True)
def database():
    admin = _schema_engine()
    with admin.begin() as connection:
        connection.execute(text(f'DROP SCHEMA IF EXISTS "{TEST_SCHEMA}" CASCADE'))
        connection.execute(text(f'CREATE SCHEMA "{TEST_SCHEMA}"'))
    admin.dispose()

    run_migrations(TEST_SCHEMA)
    yield

    from app.db import get_engine

    get_engine().dispose()
    admin = _schema_engine()
    with admin.begin() as connection:
        connection.execute(text(f'DROP SCHEMA IF EXISTS "{TEST_SCHEMA}" CASCADE'))
    admin.dispose()


@pytest.fixture(scope="session")
def engine(database):
    from app.db import get_engine

    return get_engine()


@pytest.fixture(autouse=True)
def clean_tables(engine):
    with engine.begin() as connection:
        connection.execute(
            text("TRUNCATE TABLE membership_application, membership_application_seq RESTART IDENTITY")
        )
    yield


@pytest.fixture
def session(engine) -> Session:
    factory = sessionmaker(bind=engine, expire_on_commit=False, autoflush=False)
    with factory() as db_session:
        yield db_session
        db_session.rollback()


@pytest.fixture(scope="session")
def client(engine):
    from fastapi.testclient import TestClient

    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
