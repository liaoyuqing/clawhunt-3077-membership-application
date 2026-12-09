"""打印本仓库使用的虚构统一社会信用代码样例及校验结论。

用法：python scripts/credit_code_samples.py
退出码 0 表示全部样例符合预期。所有企业均为虚构，仅用于验证 GB 32100 校验码算法。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.domain.credit_code import CreditCodeError, check_digit, validate_credit_code  # noqa: E402

VALID = (
    "91330106MA2B3C4D5D",
    "91310115MA1K7H9P25",
    "91440300MA5F2N8Q7H",
)

INVALID = (
    ("91330106MA2B3C4D5E", "checksum", "第 18 位写成 E，按前 17 位重算应为 D"),
    ("91310115MA1K7H9P2I", "charset", "第 18 位 I 不在 GB 32100 字符集内"),
    ("91440300MA5F2N8Q7", "length", "只有 17 位，少一位"),
    ("91ABCDEFMA2B3C4D5X", "structure", "第 3–8 位应为数字，这里是字母"),
)


def main() -> int:
    failures = 0

    print("有效样例（第 18 位由前 17 位实算）")
    for code in VALID:
        accepted = validate_credit_code(code) == code
        failures += 0 if accepted else 1
        print(f"  {code}  expected_check={check_digit(code[:17])}  accepted={accepted}")

    print("无效样例（应被拒绝）")
    for code, expected_reason, why in INVALID:
        try:
            validate_credit_code(code)
        except CreditCodeError as error:
            ok = error.reason == expected_reason
            failures += 0 if ok else 1
            print(f"  {code}  reason={error.reason}  expected={expected_reason}  ok={ok}  ({why})")
        else:
            failures += 1
            print(f"  {code}  ACCEPTED BUT SHOULD FAIL  ({why})")

    print(f"failures={failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
