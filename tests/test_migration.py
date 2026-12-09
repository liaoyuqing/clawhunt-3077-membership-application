"""The Alembic migration builds and removes the whole schema on PostgreSQL 16."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect, text

REPO_ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "clawhunt_3077_mig"
DATABASE_URL = __import__("os").environ["MEMBERSHIP_DATABASE_URL"]


def _config() -> Config:
    config = Config(str(REPO_ROOT / "alembic.ini"))
    config.set_main_option("script_location", str(REPO_ROOT / "alembic"))
    return config


def _fresh_schema():
    admin = create_engine(DATABASE_URL, future=True)
    with admin.begin() as connection:
        connection.execute(text(f'DROP SCHEMA IF EXISTS "{SCHEMA}" CASCADE'))
        connection.execute(text(f'CREATE SCHEMA "{SCHEMA}"'))
    admin.dispose()
    return create_engine(
        DATABASE_URL, future=True, connect_args={"options": f"-csearch_path={SCHEMA},public"}
    )


def _drop_schema(engine) -> None:
    engine.dispose()
    admin = create_engine(DATABASE_URL, future=True)
    with admin.begin() as connection:
        connection.execute(text(f'DROP SCHEMA IF EXISTS "{SCHEMA}" CASCADE'))
    admin.dispose()


@pytest.fixture()
def migrated(monkeypatch):
    monkeypatch.setenv("MEMBERSHIP_DB_SCHEMA", SCHEMA)
    _fresh_schema().dispose()
    command.upgrade(_config(), "head")
    engine = create_engine(
        DATABASE_URL, future=True, connect_args={"options": f"-csearch_path={SCHEMA},public"}
    )
    yield engine
    _drop_schema(engine)


def test_upgrade_creates_the_documented_objects(migrated) -> None:
    inspector = inspect(migrated)
    tables = set(inspector.get_table_names())
    assert {"membership_application", "membership_application_seq", "alembic_version"} <= tables

    with migrated.connect() as connection:
        assert connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one() == "0001"

    indexes = {index["name"] for index in inspector.get_indexes("membership_application")}
    assert "uq_ma_application_no" in indexes
    checks = {item["name"] for item in inspector.get_check_constraints("membership_application")}
    assert "ck_ma_description_length" in checks
    assert "ck_ma_status" in checks


def test_downgrade_removes_everything(migrated) -> None:
    command.downgrade(_config(), "base")
    inspector = inspect(migrated)
    tables = set(inspector.get_table_names())
    assert "membership_application" not in tables
    assert "membership_application_seq" not in tables


def test_a_second_upgrade_is_idempotent(migrated) -> None:
    command.downgrade(_config(), "base")
    command.upgrade(_config(), "head")
    inspector = inspect(migrated)
    assert "membership_application" in set(inspector.get_table_names())
