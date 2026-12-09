"""Re-encrypt contact columns with the current key ring and refresh digests.

Run after adding a new key at the front of MEMBERSHIP_FIELD_KEYS and
MEMBERSHIP_HASH_KEYS. Reads every row with the configured ring (old keys still
present), writes the contact fields back so they are encrypted with the first
key, and recomputes mobile_hash plus dedupe_key under the first hash key.
"""

from __future__ import annotations

from sqlalchemy import select

from app.config import Settings
from app.crypto import configure_security
from app.db import get_engine, get_sessionmaker
from app.domain.dedupe import build_dedupe_identity
from app.models.application import MembershipApplication


def main() -> int:
    settings = Settings.from_env()
    configure_security(settings.field_keys, settings.hash_keys)
    session_factory = get_sessionmaker()
    rotated = 0
    with session_factory() as session:
        for row in session.scalars(select(MembershipApplication)):
            identity = build_dedupe_identity(
                mobile=row.mobile,
                company_name=row.company_name,
                unified_credit_code=row.unified_credit_code,
            )
            row.mobile = row.mobile
            if row.wechat_id is not None:
                row.wechat_id = row.wechat_id
            row.mobile_hash = identity.mobile_hash
            row.dedupe_key = identity.dedupe_key
            rotated += 1
        session.commit()
    print(f"reencrypted rows={rotated}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
