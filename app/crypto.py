"""Field encryption and keyed hashing for personal contact fields.

mobile and wechat_id are stored as Fernet tokens (AES-128-CBC, random IV,
HMAC-SHA256 tag). mobile_hash is a versioned HMAC-SHA256 digest over the
normalised mobile number so the intake path can detect duplicates without
comparing plaintext. Both sides accept a comma separated key ring: the first
key writes, every configured key reads, so a rotation only needs a restart.
"""

from __future__ import annotations

import hashlib
import hmac
import re
from collections.abc import Sequence
from typing import Optional, Union

from cryptography.fernet import Fernet, InvalidToken, MultiFernet

from app.config import ConfigurationError

MOBILE_PATTERN = re.compile(r"^1[3-9]\d{9}$")
_MOBILE_NOISE = re.compile(r"[\s\-()]")
HASH_VERSION = "v1"


class CipherNotConfigured(RuntimeError):
    """No field key was configured before a field was read or written."""


class DecryptionError(RuntimeError):
    """A stored token cannot be decrypted with the configured field keys."""


def _split_keys(keys: Union[str, Sequence[str]]) -> list[str]:
    if isinstance(keys, str):
        parts = keys.split(",")
    else:
        parts = list(keys)
    cleaned = [part.strip() for part in parts if part and part.strip()]
    if not cleaned:
        raise ConfigurationError("at least one field key is required")
    return cleaned


class FieldCipher:
    """MultiFernet wrapper: first key encrypts, all keys decrypt."""

    def __init__(self, keys: Union[str, Sequence[str]]) -> None:
        try:
            self._fernet = MultiFernet([Fernet(key.encode("ascii")) for key in _split_keys(keys)])
        except (ValueError, TypeError) as exc:
            raise ConfigurationError("a configured field key is not a valid Fernet key") from exc

    def encrypt(self, plaintext: str) -> str:
        if not isinstance(plaintext, str):
            raise TypeError("encrypted field expects str")
        return self._fernet.encrypt(plaintext.encode("utf-8")).decode("ascii")

    def decrypt(self, token: str) -> str:
        try:
            return self._fernet.decrypt(token.encode("ascii")).decode("utf-8")
        except (InvalidToken, UnicodeDecodeError) as exc:
            raise DecryptionError("stored value is not a token of any field key") from exc


_cipher: Optional[FieldCipher] = None
_hash_keys: Optional[tuple[bytes, ...]] = None


def configure_field_cipher(keys: Union[str, Sequence[str]]) -> FieldCipher:
    global _cipher
    _cipher = FieldCipher(keys)
    return _cipher


def get_field_cipher() -> FieldCipher:
    if _cipher is None:
        raise CipherNotConfigured("configure_field_cipher() was not called")
    return _cipher


def configure_hash_keys(keys: Union[str, Sequence[str]]) -> None:
    global _hash_keys
    configured = tuple(key.encode("utf-8") for key in _split_keys(keys))
    _hash_keys = configured


def configure_hash_key(key: str) -> None:
    configure_hash_keys(key)


def configure_security(
    field_keys: Union[str, Sequence[str]], hash_keys: Union[str, Sequence[str]]
) -> None:
    configure_field_cipher(field_keys)
    configure_hash_keys(hash_keys)


def reset_security() -> None:
    """Test helper: forget the configured keys."""
    global _cipher, _hash_keys
    _cipher = None
    _hash_keys = None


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
    """Versioned HMAC-SHA256 of the normalised number, hex encoded."""
    if _hash_keys is None:
        raise CipherNotConfigured("configure_hash_keys() was not called")
    mobile = normalize_mobile(raw)
    digest = hmac.new(_hash_keys[0], mobile.encode("utf-8"), hashlib.sha256)
    return f"{HASH_VERSION}:{digest.hexdigest()}"


def encrypt_field(value: str) -> str:
    return get_field_cipher().encrypt(value)


def decrypt_field(token: str) -> str:
    return get_field_cipher().decrypt(token)
