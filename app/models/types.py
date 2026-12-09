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

    Reading or writing without a configured field key raises immediately, so a
    misconfigured deployment cannot silently store plaintext.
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
        return get_field_cipher().encrypt(f"{self.purpose}:{value}")

    def process_result_value(self, value, dialect):  # noqa: ANN001
        if value is None:
            return None
        payload = get_field_cipher().decrypt(value)
        prefix = f"{self.purpose}:"
        if not payload.startswith(prefix):
            raise ValueError(
                f"ciphertext bound to a different column: expected {self.purpose!r}"
            )
        return payload[len(prefix):]
