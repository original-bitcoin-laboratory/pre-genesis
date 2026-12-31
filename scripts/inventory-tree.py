#!/usr/bin/env python3
"""Generate a deterministic manifest for an extracted source tree."""

from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
import stat
from pathlib import Path

CHUNK = 1024 * 1024


def size_and_sha256(path: Path) -> tuple[int, str]:
    size = 0
    digest = hashlib.sha256()
    with path.open("rb") as source:
        while block := source.read(CHUNK):
            size += len(block)
            digest.update(block)
    return size, digest.hexdigest()


def raise_walk_error(error: OSError) -> None:
    raise error


def is_regular_file(path: Path) -> bool:
    # Path.is_file() can hide I/O errors, including denied access.
    try:
        return stat.S_ISREG(path.stat().st_mode)
    except OSError as error:
        # A symlink without a resolvable target contributes no regular file.
        if error.errno in (errno.ENOENT, errno.ENOTDIR, errno.ELOOP) and path.is_symlink():
            return False
        raise


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("tree", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--root", help="manifest root label (defaults to the source directory name)")
    args = parser.parse_args()

    tree = args.tree.resolve()
    if not tree.is_dir():
        parser.error(f"not a directory: {tree}")

    # A previous manifest may already exist inside the tree being inventoried.
    output = args.output.resolve()
    paths = []
    try:
        for directory, _, filenames in os.walk(tree, onerror=raise_walk_error):
            paths.extend(Path(directory) / filename for filename in filenames)
    except OSError as error:
        parser.exit(1, f"error: cannot scan source tree: {error}\n")

    entries = []
    # Compare path components as strings to keep the same order on every platform.
    for path in sorted(paths, key=lambda path: path.parts):
        try:
            if not is_regular_file(path) or path.resolve() == output:
                continue
            size, digest = size_and_sha256(path)
        except OSError as error:
            parser.exit(1, f"error: cannot read source file: {error}\n")
        entries.append(
            {
                "path": path.relative_to(tree).as_posix(),
                "size": size,
                "sha256": digest,
            }
        )

    root = tree.name if args.root is None else args.root
    payload = {"schema": 1, "root": root, "file_count": len(entries), "files": entries}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # LF on every platform, so the manifest's bytes do not depend on where it was generated.
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {args.output} ({len(entries)} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
