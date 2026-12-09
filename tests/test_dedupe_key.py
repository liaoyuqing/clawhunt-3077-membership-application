"""AC2: the same company seen through different spellings yields one dedupe key."""

from __future__ import annotations

import re

from app.crypto import hash_mobile
from app.domain.dedupe import build_dedupe_identity
from tests.helpers import COMPANY_NAME_VARIANTS, VALID_CREDIT_CODES

HEX64 = re.compile(r"^[0-9a-f]{64}$")
HASH_PATTERN = re.compile(r"^v1:[0-9a-f]{64}$")


def test_company_name_variants_share_one_dedupe_key() -> None:
    identities = [
        build_dedupe_identity(mobile="13800138000", company_name=name)
        for name in COMPANY_NAME_VARIANTS
    ]
    assert len({item.dedupe_key for item in identities}) == 1
    assert len({item.mobile_hash for item in identities}) == 1
    assert identities[0].company_key == "NAME:星桥(杭州)科技有限公司"


def test_bracket_variants_share_one_dedupe_key() -> None:
    cases = [
        ("（杭州）星桥科技", "(杭州)星桥科技"),
        ("［甲］乙科技", "[甲]乙科技"),
        ("｛丙｝丁科技", "{丙}丁科技"),
    ]
    for full, half in cases:
        left = build_dedupe_identity(mobile="13800138000", company_name=full)
        right = build_dedupe_identity(mobile="13800138000", company_name=half)
        assert left.dedupe_key == right.dedupe_key, (full, half)


def test_mobile_is_part_of_the_key() -> None:
    first = build_dedupe_identity(mobile="13800138000", company_name="星桥（杭州）科技有限公司")
    second = build_dedupe_identity(mobile="13900139000", company_name="星桥（杭州）科技有限公司")
    assert first.mobile_hash != second.mobile_hash
    assert first.company_key == second.company_key
    assert first.dedupe_key != second.dedupe_key


def test_different_companies_do_not_collide() -> None:
    first = build_dedupe_identity(mobile="13800138000", company_name="星桥（杭州）科技有限公司")
    second = build_dedupe_identity(mobile="13800138000", company_name="云帆（杭州）科技有限公司")
    assert first.dedupe_key != second.dedupe_key


def test_credit_code_takes_priority_over_the_name() -> None:
    first = build_dedupe_identity(
        mobile="13800138000",
        company_name=" 星桥（杭州）科技有限公司 ",
        unified_credit_code=VALID_CREDIT_CODES[0],
    )
    second = build_dedupe_identity(
        mobile="+86 138-0013-8000",
        company_name="Star Bridge 科技",
        unified_credit_code=VALID_CREDIT_CODES[0].lower(),
    )
    assert first.company_key == "UCC:" + VALID_CREDIT_CODES[0]
    assert first.dedupe_key == second.dedupe_key


def test_identity_changes_when_the_credit_code_appears() -> None:
    without_code = build_dedupe_identity(mobile="13800138000", company_name="星桥（杭州）科技有限公司")
    with_code = build_dedupe_identity(
        mobile="13800138000",
        company_name="星桥（杭州）科技有限公司",
        unified_credit_code=VALID_CREDIT_CODES[0],
    )
    assert without_code.dedupe_key != with_code.dedupe_key


def test_keys_are_sha256_hex_and_hash_is_keyed() -> None:
    identity = build_dedupe_identity(mobile="13800138000", company_name="星桥（杭州）科技有限公司")
    assert HEX64.match(identity.dedupe_key)
    assert HASH_PATTERN.match(identity.mobile_hash)
    assert identity.mobile_hash == hash_mobile("138 0013 8000")
