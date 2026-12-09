"""Deduplication identity: keyed mobile digest plus a normalised company key."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from app.crypto import hash_mobile
from app.domain.company_name import normalize_company_name
from app.domain.credit_code import validate_credit_code


@dataclass(frozen=True)
class DedupeIdentity:
    mobile_hash: str
    company_key: str
    dedupe_key: str


def company_identity(company_name: str, unified_credit_code: str | None = None) -> str:
    """Credit code wins; otherwise the normalised name is the identity."""
    code = validate_credit_code(unified_credit_code)
    if code:
        return "UCC:" + code
    return "NAME:" + normalize_company_name(company_name)


def build_dedupe_identity(
    *,
    mobile: str,
    company_name: str,
    unified_credit_code: str | None = None,
) -> DedupeIdentity:
    mobile_digest = hash_mobile(mobile)
    company_key = company_identity(company_name, unified_credit_code)
    raw = f"{mobile_digest}|{company_key}".encode("utf-8")
    return DedupeIdentity(
        mobile_hash=mobile_digest,
        company_key=company_key,
        dedupe_key=hashlib.sha256(raw).hexdigest(),
    )
