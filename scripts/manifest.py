#!/usr/bin/env python3
"""Create or verify docs/checks/MANIFEST.sha256 for every tracked file.

Usage:
    python scripts/manifest.py --write   # regenerate the manifest
    python scripts/manifest.py           # verify the working tree against it
"""

from __future__ import annotations

import hashlib
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "docs" / "checks" / "MANIFEST.sha256"
EXCLUDED = {"docs/checks/MANIFEST.sha256"}


def tracked_files() -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(ROOT), "ls-files", "-z", "-co", "--exclude-standard"],
        check=True,
        capture_output=True,
    ).stdout
    names = {name for name in out.decode("utf-8").split("\0") if name}
    return sorted(names - EXCLUDED)


def digest(path: pathlib.Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def write_manifest() -> int:
    lines = [f"{digest(ROOT / name)}  {name}" for name in tracked_files()]
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    MANIFEST.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"manifest_written files={len(lines)} path=docs/checks/MANIFEST.sha256")
    return 0


def verify_manifest() -> int:
    if not MANIFEST.exists():
        print("manifest_missing: docs/checks/MANIFEST.sha256", file=sys.stderr)
        return 1
    failures = 0
    checked = 0
    for raw in MANIFEST.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            print(f"malformed: {raw}", file=sys.stderr)
            failures += 1
            continue
        expected, name = parts[0], parts[1].strip()
        path = ROOT / name
        checked += 1
        if not path.is_file():
            print(f"missing: {name}", file=sys.stderr)
            failures += 1
            continue
        actual = digest(path)
        if actual != expected:
            print(f"mismatch: {name} expected={expected[:16]} actual={actual[:16]}", file=sys.stderr)
            failures += 1
    if failures:
        print(f"manifest_failed checked={checked} failures={failures}", file=sys.stderr)
        return 1
    print(f"manifest_ok files={checked}")
    return 0


def main() -> int:
    if "--write" in sys.argv[1:]:
        return write_manifest()
    return verify_manifest()


if __name__ == "__main__":
    raise SystemExit(main())
