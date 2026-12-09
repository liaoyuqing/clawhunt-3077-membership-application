"""AC1: GB 32100 check digit validation, three valid and three invalid samples."""

from __future__ import annotations

import pytest

from app.domain.credit_code import (
    CreditCodeError,
    check_digit,
    is_valid_credit_code,
    validate_credit_code,
)
from tests.helpers import INVALID_CREDIT_CODES, VALID_CREDIT_CODES


@pytest.mark.parametrize("code", VALID_CREDIT_CODES)
def test_three_valid_codes_are_accepted(code: str) -> None:
    assert validate_credit_code(code) == code
    assert is_valid_credit_code(code) is True


@pytest.mark.parametrize(("code", "reason"), INVALID_CREDIT_CODES)
def test_three_invalid_codes_are_rejected(code: str, reason: str) -> None:
    with pytest.raises(CreditCodeError) as excinfo:
        validate_credit_code(code)
    assert excinfo.value.reason == reason
    assert is_valid_credit_code(code) is False


def test_structure_requires_numeric_division() -> None:
    with pytest.raises(CreditCodeError) as excinfo:
        validate_credit_code("91ABCDEFMA2B3C4D5X")
    assert excinfo.value.reason == "structure"


def test_check_digit_is_recomputed_from_the_first_17() -> None:
    for code in VALID_CREDIT_CODES:
        assert check_digit(code[:17]) == code[17]


def test_lowercase_and_spaces_are_normalised_not_rejected() -> None:
    assert validate_credit_code(" 91330106ma2b3c4d5d ") == VALID_CREDIT_CODES[0]
    assert validate_credit_code("9133 0106 MA2B3C4D5D") == VALID_CREDIT_CODES[0]


def test_empty_values_are_allowed() -> None:
    assert validate_credit_code(None) is None
    assert validate_credit_code("   ") is None


def test_type_error_carries_its_own_reason() -> None:
    with pytest.raises(CreditCodeError) as excinfo:
        validate_credit_code(91330106)  # type: ignore[arg-type]
    assert excinfo.value.reason == "type"
