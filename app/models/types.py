"""Column type that encrypts on write and decrypts on read."""

from __future__ import annotations

from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator

from app.crypto import get_field_cipher


class EncryptedText(TypeDecorator):
    """Fernet token stored in a TEXT column, bound to one logical column.

    The plaintext is prefixed with ``<purpose>:`` before encryption, so a token
    copied from another column (for example ``wechat_id`` into ``mobile``)
    decrypts to a value whose prefix does not match and is rejected instead of
    being accepted as valid data. The prefix lives inside the ciphertext: the
    stored value is still a plain Fernet token and leaks no column semantics.

    Failures never fall back to plaintext: a failed bind raises, and a load that
    does not look like a Fernet token (or cannot be decrypted) raises. The
    database therefore only ever holds ciphertext once this type is used.
    """

    impl = Text
    cache_ok = False

    def __init__(self, purpose: str) -> None:
        if not purpose or ":" in purpose:
            raise ValueError("purpose must be a non-empty label without ':'")
        self.purpose = purpose
        super().__init__()

    def process_bind_param(self, value, dialect):  # noqa: ANN001
        if value is None:
            return None
        if not isinstance(value, str):
            raise TypeError("encrypted field expects str")
        token = get_field_cipher().encrypt(f"{self.purpose}:{value}")
        if not token.startswith("gAAAAA"):
            raise ValueError("cipher produced a value that is not a Fernet token")
        return token

    def process_result_value(self, value, dialect):  # noqa: ANN001
        if value is None:
            return None
        if not isinstance(value, str) or not value.startswith("gAAAAA"):
            raise ValueError("refusing to load a value that is not a Fernet token")
        try:
            payload = get_field_cipher().decrypt(value)
        except Exception as error:  # noqa: BLE001
            raise ValueError("stored ciphertext cannot be decrypted") from error
        prefix = f"{self.purpose}:"
        if not payload.startswith(prefix):
            raise ValueError(
                f"ciphertext bound to a different column: expected {self.purpose!r}"
            )
        return payload[len(prefix):]
