"""Runtime configuration, read from the process environment only.

No secret has a default value: a missing variable stops the process instead of
silently falling back to a well-known key. Key variables accept a comma
separated key ring; the first key encrypts, every key decrypts.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass


class ConfigurationError(RuntimeError):
    """A required environment variable is missing or malformed."""


SCHEMA_PATTERN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,62}$")


def _read(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigurationError(f"environment variable {name} is required")
    return value


def _read_keyring(primary: str, legacy: str) -> tuple[str, ...]:
    for name in (primary, legacy):
        raw = os.environ.get(name, "").strip()
        if not raw:
            continue
        keys = tuple(key.strip() for key in raw.split(",") if key.strip())
        if not keys:
            raise ConfigurationError(f"environment variable {name} is empty")
        return keys
    raise ConfigurationError(f"environment variable {primary} (or {legacy}) is required")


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
    field_keys: tuple[str, ...]
    hash_keys: tuple[str, ...]
    db_schema: str = "public"

    @property
    def field_key(self) -> str:
        return self.field_keys[0]

    @property
    def hash_key(self) -> str:
        return self.hash_keys[0]

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            database_url=database_url_from_env(),
            field_keys=_read_keyring("MEMBERSHIP_FIELD_KEYS", "MEMBERSHIP_FIELD_KEY"),
            hash_keys=_read_keyring("MEMBERSHIP_HASH_KEYS", "MEMBERSHIP_HASH_KEY"),
            db_schema=schema_from_env(),
        )
