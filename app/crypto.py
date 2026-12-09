"""Field encryption and keyed hashing for personal contact fields.

mobile and wechat_id are stored as Fernet tokens (AES-128-CBC with a random IV
and an HMAC-SHA256 tag). mobile_hash is an HMAC-SHA256 digest over the
normalised mobile number so the intake path can detect duplicates without
comparing plaintext. Both keys come from the environment; nothing is generated
or persisted by the application.
"""

from __future__ import annotations

import hashlib
import hmac
import re
from typing import Optional

from cryptography.fernet import Fernet, InvalidToken

from app.config import ConfigurationError

MOBILE_PATTERN = re.compile(r"^1[3-9]\d{9}$")
_MOBILE_NOISE = re.compile(r"[\s\-()]")


class CipherNotConfigured(RuntimeError):
    """No field key was configured before a field was read or written."""


class DecryptionError(RuntimeError):
    """A stored token cannot be decrypted with the configured field key."""


class FieldCipher:
    """Thin, testable wrapper around Fernet."""

    def __init__(self, key: str) -> None:
        try:
            self._fernet = Fernet(key.encode("ascii"))
        except (ValueError, TypeError) as exc:  # malformed base64 / wrong length
            raise ConfigurationError("MEMBERSHIP_FIELD_KEY is not a valid Fernet key") from exc

    def encrypt(self, plaintext: str) -> str:
        if not isinstance(plaintext, str):
            raise TypeError("encrypted field expects str")
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("ascii")

    def decrypt(self, token: str) -> str:
        try:
            return self._fernet.decrypt(token.encode("ascii")).decode("utf-8")
        except (InvalidToken, UnicodeDecodeError) as exc:
            raise DecryptionError("stored value is not a token of this field key") from exc


_cipher: Optional[FieldCipher] = None
_hash_key: Optional[bytes] = None


def configure_field_cipher(key: str) -> FieldCipher:
    global _cipher
    _cipher = FieldCipher(key)
    return _cipher


def get_field_cipher() -> FieldCipher:
    if _cipher is None:
        raise CipherNotConfigured("configure_field_cipher() was not called")
    return _cipher


def configure_hash_key(key: str) -> None:
    global _hash_key
    if not key or not key.strip():
        raise ConfigurationError("MEMBERSHIP_HASH_KEY must not be empty")
    _hash_key = key.encode("utf-8")


def configure_security(field_key: str, hash_key: str) -> None:
    configure_field_cipher(field_key)
    configure_hash_key(hash_key)


def reset_security() -> None:
    """Test helper: forget the configured keys."""
    global _cipher, _hash_key
    _cipher = None
    _hash_key = None


def normalize_mobile(raw: str) -> str:
    """Return 11 mainland digits, accepting spaces, dashes and a +86 prefix."""
    if not isinstance(raw, str):
        raise ValueError("mobile must be a string")
    digits = _MOBILE_NOISE.sub("", raw.strip())
    if digits.startswith("+"):
        digits = digits[1:]
    if digits.startswith("86") and len(digits) == 13:
        digits = digits[2:]
    if not MOBILE_PATTERN.match(digits):
        raise ValueError("mobile must be an 11-digit mainland number starting with 1")
    return digits


def hash_mobile(raw: str) -> str:
    """HMAC-SHA256 of the normalised number, hex encoded."""
    if _hash_key is None:
        raise CipherNotConfigured("configure_hash_key() was not called")
    mobile = normalize_mobile(raw)
    digest = hmac.new(_hash_key, mobile.encode("utf-8"), hashlib.sha256)
    return digest.hexdigest()


def encrypt_field(value: str) -> str:
    return get_field_cipher().encrypt(value)


def decrypt_field(token: str) -> str:
    return get_field_cipher().decrypt(token)
