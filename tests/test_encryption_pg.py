"""AC3: the raw database columns hold ciphertext, never the plaintext value."""

from __future__ import annotations

import re

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import StatementError

from app.crypto import get_field_cipher, hash_mobile
from app.models.application import MembershipApplication
from app.services.applications import MembershipApplicationService
from tests.helpers import CONTEXT, make_payload

HASH_PATTERN = re.compile(r"^v1:[0-9a-f]{64}$")


def _submit(session, **overrides):
    result = MembershipApplicationService(session).submit(make_payload(**overrides), CONTEXT)
    session.commit()
    return result.application


def test_raw_mobile_and_wechat_columns_are_ciphertext(session) -> None:
    application = _submit(session)
    mobile_plain = "13800138000"
    wechat_plain = "xingqiao_demo"

    raw = session.execute(text("SELECT mobile, wechat_id FROM membership_application")).one()
    assert raw.mobile != mobile_plain
    assert wechat_plain not in raw.wechat_id
    assert raw.mobile.startswith("gAAAAA")
    assert raw.wechat_id.startswith("gAAAAA")
    assert len(raw.mobile) >= 100

    cipher = get_field_cipher()
    assert cipher.decrypt(raw.mobile) == f"mobile:{mobile_plain}"
    assert cipher.decrypt(raw.wechat_id) == f"wechat_id:{wechat_plain}"

    session.expire_all()
    loaded = session.get(MembershipApplication, application.id)
    assert loaded.mobile == mobile_plain
    assert loaded.wechat_id == wechat_plain


def test_ciphertext_cannot_be_swapped_between_columns(session) -> None:
    _submit(session)
    session.execute(
        text("UPDATE membership_application SET mobile = wechat_id, wechat_id = mobile")
    )
    session.expire_all()
    with pytest.raises(ValueError, match="bound to a different column"):
        session.execute(select(MembershipApplication.mobile)).scalars().all()


def test_plaintext_written_directly_is_refused_on_load(session) -> None:
    application = _submit(session)
    session.execute(
        text("UPDATE membership_application SET mobile = '13800138000' WHERE id = :id"),
        {"id": application.id},
    )
    session.expire_all()
    with pytest.raises(ValueError, match="not a Fernet token"):
        session.execute(
            select(MembershipApplication.mobile).where(
                MembershipApplication.id == application.id
            )
        ).scalars().all()


def test_failed_bind_never_stores_plaintext(session) -> None:
    application = _submit(session)
    loaded = session.get(MembershipApplication, application.id)
    loaded.mobile = 13800138000  # type: ignore[assignment]
    with pytest.raises(StatementError) as failure:
        session.commit()
    assert isinstance(failure.value.orig, TypeError)
    session.rollback()
    raw = session.execute(
        text("SELECT mobile FROM membership_application WHERE id = :id"),
        {"id": application.id},
    ).scalar_one()
    assert raw.startswith("gAAAAA")
    assert "13800138000" not in raw


def test_mobile_hash_is_a_keyed_digest(session) -> None:
    _submit(session)
    raw = session.execute(text("SELECT mobile_hash FROM membership_application")).scalar_one()
    assert HASH_PATTERN.match(raw)
    assert raw == hash_mobile("13800138000")
    assert raw != "13800138000"


def test_plaintext_is_not_searchable_in_the_column(session) -> None:
    _submit(session)
    matches = session.execute(
        text("SELECT count(*) FROM membership_application WHERE mobile = :plain"),
        {"plain": "13800138000"},
    ).scalar_one()
    assert matches == 0


def test_two_rows_with_the_same_mobile_have_different_tokens(session) -> None:
    _submit(session, company_name="星桥（杭州）科技有限公司")
    _submit(session, company_name="云帆（杭州）科技有限公司")
    rows = session.execute(text("SELECT mobile, mobile_hash FROM membership_application")).all()
    assert len(rows) == 2
    assert rows[0].mobile != rows[1].mobile  # random IV per write
    assert rows[0].mobile_hash == rows[1].mobile_hash  # same deterministic digest


def test_wechat_id_is_optional(session) -> None:
    _submit(session, wechat_id=None)
    raw = session.execute(text("SELECT wechat_id, mobile FROM membership_application")).one()
    assert raw.wechat_id is None
    assert raw.mobile.startswith("gAAAAA")


def test_service_returns_plaintext_but_writes_ciphertext(session) -> None:
    application = _submit(session)
    stored = session.execute(
        select(MembershipApplication.mobile).where(MembershipApplication.id == application.id)
    ).scalar_one()
    assert stored == "13800138000"  # the ORM type decrypts on read
    raw = session.execute(
        text("SELECT mobile FROM membership_application WHERE id = :id"), {"id": application.id}
    ).scalar_one()
    assert raw != stored
