"""Runtime configuration, read from the process environment only.

No secret has a default value: a missing variable stops the process instead of
silently falling back to a well-known key.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass


class ConfigurationError(RuntimeError):
    """A required environment variable is missing or malformed."""


REQUIRED_VARIABLES = (
    "MEMBERSHIP_DATABASE_URL",
    "MEMBERSHIP_FIELD_KEY",
    "MEMBERSHIP_HASH_KEY",
)

SCHEMA_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,62}$")


def _read(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigurationError(f"environment variable {name} is required")
    return value


def database_url_from_env() -> str:
    """SQLAlchemy URL of the PostgreSQL 16 database."""
    url = _read("MEMBERSHIP_DATABASE_URL")
    if not url.startswith("postgresql"):
        raise ConfigurationError("MEMBERSHIP_DATABASE_URL must be a postgresql URL")
    return url


def schema_from_env() -> str:
    """Schema searched first; every table is created there."""
    schema = os.environ.get("MEMBERSHIP_DB_SCHEMA", "public").strip() or "public"
    if not SCHEMA_PATTERN.match(schema):
        raise ConfigurationError("MEMBERSHIP_DB_SCHEMA is not a valid identifier")
    return schema


@dataclass(frozen=True)
class Settings:
    database_url: str
    field_key: str
    hash_key: str
    db_schema: str = "public"

    @classmethod
    def from_env(cls) -> "Settings":
        missing = [name for name in REQUIRED_VARIABLES if not os.environ.get(name, "").strip()]
        if missing:
            raise ConfigurationError("missing environment variable(s): " + ", ".join(missing))
        return cls(
            database_url=database_url_from_env(),
            field_key=_read("MEMBERSHIP_FIELD_KEY"),
            hash_key=_read("MEMBERSHIP_HASH_KEY"),
            db_schema=schema_from_env(),
        )
