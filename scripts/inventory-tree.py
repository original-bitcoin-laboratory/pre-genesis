#!/usr/bin/env python3
"""Generate a deterministic manifest for an extracted source tree."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

CHUNK = 1024 * 1024


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while block := f.read(CHUNK):
            h.update(block)
    return h.hexdigest()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("tree", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    tree = args.tree.resolve()
    if not tree.is_dir():
        parser.error(f"not a directory: {tree}")

    # A previous manifest may already exist inside the tree being inventoried.
    output = args.output.resolve()
    entries = []
    # Compare path components as strings to keep the same order on every platform.
    for path in sorted(tree.rglob("*"), key=lambda path: path.parts):
        if not path.is_file() or path.resolve() == output:
            continue
        entries.append(
            {
                "path": path.relative_to(tree).as_posix(),
                "size": path.stat().st_size,
                "sha256": sha256(path),
            }
        )

    payload = {"schema": 1, "root": tree.name, "file_count": len(entries), "files": entries}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # LF on every platform, so the manifest's bytes do not depend on where it was generated.
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {args.output} ({len(entries)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
