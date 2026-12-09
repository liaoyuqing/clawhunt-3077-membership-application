"""Company name normalisation rules used before hashing the dedupe key."""

from __future__ import annotations

import pytest

from app.domain.company_name import CompanyNameError, normalize_company_name
from tests.helpers import COMPANY_NAME_VARIANTS


def test_full_width_half_width_and_spacing_variants_collapse() -> None:
    normalised = {normalize_company_name(value) for value in COMPANY_NAME_VARIANTS}
    assert normalised == {"星桥(杭州)科技有限公司"}


def test_full_width_ascii_is_folded() -> None:
    assert normalize_company_name("ＡＢＣ（上海）有限公司") == "ABC(上海)有限公司"


def test_bracket_families_are_folded_to_ascii() -> None:
    cases = [
        ("（杭州）星桥科技", "(杭州)星桥科技"),
        ("［甲］乙科技", "[甲]乙科技"),
        ("｛丙｝丁科技", "{丙}丁科技"),
        ("【戊】己科技", "[戊]己科技"),
    ]
    for full, half in cases:
        assert normalize_company_name(full) == normalize_company_name(half)


def test_ascii_letters_are_uppercased() -> None:
    assert normalize_company_name("acme 科技") == "ACME科技"


def test_empty_name_is_rejected() -> None:
    for value in ("", "   ", "\u3000\u3000"):
        with pytest.raises(CompanyNameError):
            normalize_company_name(value)


def test_overlong_name_is_rejected() -> None:
    with pytest.raises(CompanyNameError):
        normalize_company_name("桥" * 201)
