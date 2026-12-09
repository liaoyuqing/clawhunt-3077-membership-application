"""Key rotation: a key ring decrypts old tokens while the new key writes."""

from __future__ import annotations

import os

import pytest
from cryptography.fernet import Fernet

from app.crypto import (
    CipherNotConfigured,
    DecryptionError,
    configure_security,
    decrypt_field,
    encrypt_field,
    get_field_cipher,
    hash_mobile,
    reset_security,
)


@pytest.fixture(autouse=True)
def restore_configured_keys():
    yield
    configure_security(os.environ["MEMBERSHIP_FIELD_KEY"], os.environ["MEMBERSHIP_HASH_KEY"])


def test_old_token_survives_rotation_and_new_writes_use_the_first_key() -> None:
    old = Fernet.generate_key().decode("ascii")
    new = Fernet.generate_key().decode("ascii")
    configure_security(old, "old-hash")
    legacy_token = encrypt_field("13800138000")

    configure_security([new, old], ["new-hash", "old-hash"])
    assert decrypt_field(legacy_token) == "13800138000"
    fresh_token = encrypt_field("13800138000")

    configure_security(old, "old-hash")
    with pytest.raises(DecryptionError):
        decrypt_field(fresh_token)


def test_hash_is_versioned_and_normalises_the_number_first() -> None:
    configure_security(Fernet.generate_key().decode("ascii"), ["hash-v1", "hash-v0"])
    digest = hash_mobile("13800138000")
    assert digest.startswith("v1:")
    assert len(digest) == 67
    assert digest == hash_mobile("+86 138-0013-8000")
    assert digest != hash_mobile("13900139000")


def test_unconfigured_security_is_rejected() -> None:
    reset_security()
    with pytest.raises(CipherNotConfigured):
        get_field_cipher()
    with pytest.raises(CipherNotConfigured):
        hash_mobile("13800138000")

