"""Column type that encrypts on write and decrypts on read."""

from __future__ import annotations

from sqlalchemy import Text
from sqlalchemy.types import TypeDecorator

from app.crypto import get_field_cipher


class EncryptedText(TypeDecorator):
    """Fernet token stored in a TEXT column.

    Reading or writing without a configured field key raises immediately, so a
    misconfigured deployment cannot silently store plaintext.
    """

    impl = Text
    cache_ok = True

    def process_bind_param(self, value, dialect):  # noqa: ANN001
        if value is None:
            return None
        if not isinstance(value, str):
            raise TypeError("encrypted field expects str")
        return get_field_cipher().encrypt(value)

    def process_result_value(self, value, dialect):  # noqa: ANN001
        if value is None:
            return None
        return get_field_cipher().decrypt(value)
