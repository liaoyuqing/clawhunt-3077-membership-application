"""Print every GB 32100-2015 check-digit step for one or more credit codes.

Standard library only: no project import, no database, no network.
Usage: python scripts/credit_code_check.py 91330106MA2B3C4D5D [...]
"""

from __future__ import annotations

import sys

CHARSET = "0123456789ABCDEFGHJKLMNPQRTUWXY"
WEIGHTS = (1, 3, 9, 27, 19, 26, 16, 17, 20, 29, 25, 13, 8, 24, 10, 30, 28)


def explain(code: str) -> bool:
    code = code.strip().upper()
    print(f"code={code}")
    if len(code) != 18 or any(char not in CHARSET for char in code):
        print("invalid: need 18 characters from the GB 32100 alphabet")
        return False
    total = 0
    print("pos char index weight product")
    for pos, (char, weight) in enumerate(zip(code[:17], WEIGHTS), start=1):
        value = CHARSET.index(char)
        product = value * weight
        total += product
        print(f"{pos:>3} {char:>4} {value:>5} {weight:>6} {product:>7}")
    remainder = total % 31
    index = (31 - remainder) % 31
    expected = CHARSET[index]
    print(f"total={total}")
    print(f"total mod 31={remainder}")
    print(f"(31 - mod) mod 31={index}")
    print(f"CHARSET[{index}]={expected}")
    print(f"expected={expected} actual={code[17]} valid={expected == code[17]}")
    return expected == code[17]


def main(argv: list[str]) -> int:
    codes = argv[1:] or [line.strip() for line in sys.stdin if line.strip()]
    if not codes:
        print("usage: python scripts/credit_code_check.py <18-char code> [...]")
        return 2
    results = [explain(code) for code in codes]
    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
