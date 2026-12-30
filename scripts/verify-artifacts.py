#!/usr/bin/env python3
"""Verify canonical archive bytes and emit a local SHA-256 manifest on success."""

from __future__ import annotations

import hashlib
import json
import stat
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Final

ROOT: Final = Path(__file__).resolve().parent.parent
REGISTRY: Final = ROOT / "manifests" / "EXPECTED_CHECKSUMS.json"
LOCAL_MANIFEST: Final = ROOT / "manifests" / "LOCAL_SHA256SUMS"
CHUNK: Final = 1024 * 1024


def digests(path: Path, algorithms: set[str]) -> dict[str, str]:
    hashers = {algorithm: hashlib.new(algorithm) for algorithm in algorithms}
    with path.open("rb") as f:
        while block := f.read(CHUNK):
            for hasher in hashers.values():
                hasher.update(block)
    return {algorithm: hasher.hexdigest() for algorithm, hasher in hashers.items()}


def main() -> int:
    registry = json.loads(REGISTRY.read_text(encoding="utf-8"))
    failures: list[str] = []
    local_sha256: list[tuple[str, str]] = []

    for item in registry["artifacts"]:
        relative = Path(item["path"])
        path = ROOT / relative
        try:
            if not stat.S_ISREG(path.stat().st_mode):
                failures.append(f"MISSING {relative}")
                continue

            print(f"VERIFY  {relative}")
            expected_digests = item["expected"]
            actual_digests = digests(path, expected_digests.keys() | {"sha256"})
        except (FileNotFoundError, NotADirectoryError):
            failures.append(f"MISSING {relative}")
            continue
        except OSError as exc:
            failures.append(f"UNREADABLE {relative}: {exc.strerror or exc}")
            continue

        for algorithm, expected in expected_digests.items():
            actual = actual_digests[algorithm]
            state = "OK" if actual.lower() == expected.lower() else "FAIL"
            print(f"  {algorithm:<7} {state}  {actual}")
            if state != "OK":
                failures.append(
                    f"MISMATCH {relative} {algorithm}: expected {expected}, got {actual}"
                )

        local_sha256.append((actual_digests["sha256"], relative.as_posix()))

    if failures:
        print("\nVerification failed:", file=sys.stderr)
        for failure in failures:
            print(f"- {failure}", file=sys.stderr)
        return 1

    # Stage the manifest on the same filesystem for an atomic replacement.
    with TemporaryDirectory(dir=LOCAL_MANIFEST.parent) as directory:
        staged = Path(directory) / LOCAL_MANIFEST.name
        staged.write_text(
            "".join(f"{value}  {path}\n" for value, path in sorted(local_sha256)),
            encoding="utf-8",
            newline="\n",  # LF on every platform: sha256sum -c reads a CR as part of the filename
        )
        staged.replace(LOCAL_MANIFEST)

    print(f"\nAll registered checksums passed. Wrote {LOCAL_MANIFEST.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
