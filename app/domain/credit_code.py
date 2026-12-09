"""GB 32100-2015 unified social credit code validation.

The 18th character is a modulus-31 check character over the first 17 characters.
Digits and letters are mapped through a 31-character alphabet that deliberately
omits I, O, S, V and Z to avoid confusion with 1, 0, 5, U and 2.
"""

from __future__ import annotations

from typing import Optional

CREDIT_CODE_LENGTH = 18
CREDIT_CODE_CHARSET = "0123456789ABCDEFGHJKLMNPQRTUWXY"
CREDIT_CODE_WEIGHTS = (1, 3, 9, 27, 19, 26, 16, 17, 20, 29, 25, 13, 8, 24, 10, 30, 28)
_DIVISION_SLICE = slice(2, 8)  # positions 3-8 hold the 6-digit administrative division


class CreditCodeError(ValueError):
    """The value is not a valid unified social credit code."""

    def __init__(self, code: str, reason: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.reason = reason


def normalize_credit_code(raw: str) -> str:
    """Uppercase, strip the ends and drop whitespace inside (copy/paste noise)."""
    if not isinstance(raw, str):
        raise CreditCodeError(str(raw), "type", "credit code must be a string")
    return "".join(raw.strip().upper().split())


def check_digit(first17: str) -> str:
    """Return the check character for the first 17 characters."""
    if len(first17) != 17:
        raise ValueError("check digit input must be 17 characters")
    total = 0
    for char, weight in zip(first17, CREDIT_CODE_WEIGHTS):
        total += CREDIT_CODE_CHARSET.index(char) * weight
    remainder = total % 31
    value = 31 - remainder
    if value == 31:
        value = 0
    return CREDIT_CODE_CHARSET[value]


def validate_credit_code(raw: Optional[str]) -> Optional[str]:
    """Return the canonical code, or None for an empty value.

    Raises CreditCodeError with one of the reason codes: type, length, charset,
    structure, checksum.
    """
    if raw is None:
        return None
    code = normalize_credit_code(raw)
    if not code:
        return None
    if len(code) != CREDIT_CODE_LENGTH:
        raise CreditCodeError(
            code, "length", f"expected {CREDIT_CODE_LENGTH} characters, got {len(code)}"
        )
    illegal = sorted({char for char in code if char not in CREDIT_CODE_CHARSET})
    if illegal:
        raise CreditCodeError(
            code, "charset", "characters outside the GB 32100 alphabet: " + " ".join(illegal)
        )
    if not code[_DIVISION_SLICE].isdigit():
        raise CreditCodeError(
            code, "structure", "administrative division positions 3-8 must be digits"
        )
    expected = check_digit(code[:17])
    if code[17] != expected:
        raise CreditCodeError(
            code, "checksum", f"check digit mismatch: expected {expected}, got {code[17]}"
        )
    return code


def is_valid_credit_code(raw: Optional[str]) -> bool:
    try:
        validate_credit_code(raw)
    except CreditCodeError:
        return False
    return True
