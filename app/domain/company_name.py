"""Company name normalisation used by the deduplication key.

Rules, in order: Unicode NFKC (which folds full-width parentheses and
full-width digits/letters to their half-width forms), drop every whitespace
character, uppercase ASCII letters, then bound the result to the column width.
The same rules are applied when a name is stored in company_name_normalized, so
the database row and the dedupe key always agree.
"""

from __future__ import annotations

import re
import unicodedata

COMPANY_NAME_MAX_LENGTH = 200
_WHITESPACE = re.compile(r"\s+", re.UNICODE)
# NFKC already folds the common full-width forms; the explicit table keeps the
# rule stable for presentation forms that NFKC leaves alone (for example 【】).
_BRACKET_MAP = str.maketrans(
    {
        "（": "(",
        "）": ")",
        "［": "[",
        "］": "]",
        "｛": "{",
        "｝": "}",
        "【": "[",
        "】": "]",
        "﹙": "(",
        "﹚": ")",
    }
)


class CompanyNameError(ValueError):
    """The company name is empty or too long after normalisation."""


def normalize_company_name(raw: str) -> str:
    if not isinstance(raw, str):
        raise CompanyNameError("company name must be a string")
    text = unicodedata.normalize("NFKC", raw.strip())
    text = text.translate(_BRACKET_MAP)
    text = _WHITESPACE.sub("", text)
    text = "".join(char.upper() if char.isascii() else char for char in text)
    if not text:
        raise CompanyNameError("company name is empty after normalisation")
    if len(text) > COMPANY_NAME_MAX_LENGTH:
        raise CompanyNameError(
            f"company name is {len(text)} characters after normalisation, limit is "
            f"{COMPANY_NAME_MAX_LENGTH}"
        )
    return text
