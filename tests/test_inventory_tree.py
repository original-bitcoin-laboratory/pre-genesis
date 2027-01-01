import hashlib
import json
import os
import runpy
import subprocess
import sys
from pathlib import Path

import pytest


INVENTORY_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "inventory-tree.py"


@pytest.mark.parametrize("output_inside_tree", [True, False], ids=["inside", "outside"])
def test_inventory_excludes_its_own_output(tmp_path, output_inside_tree):
    tree = tmp_path / "extracted"
    source = tree / "docs" / "inventory.json"
    source.parent.mkdir(parents=True)
    contents = b'{"from": "source archive"}\n'
    source.write_bytes(contents)
    output_parent = tree if output_inside_tree else tmp_path
    output = output_parent / "inventory.json"
    command = [
        sys.executable, str(INVENTORY_SCRIPT), tree.name,
        "--output", str(output.relative_to(tmp_path)),
    ]

    manifests = []
    for _ in range(2):
        subprocess.run(command, cwd=tmp_path, check=True, capture_output=True, timeout=15)
        manifests.append(output.read_bytes())

    assert manifests[0] == manifests[1]
    assert b"\r" not in manifests[1]  # LF on every platform
    assert json.loads(manifests[1]) == {
        "schema": 1,
        "root": "extracted",
        "file_count": 1,
        "files": [{
            "path": "docs/inventory.json",
            "size": len(contents),
            "sha256": hashlib.sha256(contents).hexdigest(),
        }],
    }


def test_inventory_uses_case_sensitive_path_component_order(tmp_path):
    tree = tmp_path / "extracted"
    expected = ["Z.txt", "a.txt", "docs/Z.txt", "docs/a.txt", "docs-notes.txt"]
    for relative in reversed(expected):
        source = tree / relative
        source.parent.mkdir(parents=True, exist_ok=True)
        source.write_bytes(relative.encode("utf-8"))

    output = tmp_path / "inventory.json"
    subprocess.run(
        [sys.executable, str(INVENTORY_SCRIPT), str(tree), "--output", str(output)],
        check=True, capture_output=True, timeout=15,
    )

    entries = json.loads(output.read_text(encoding="utf-8"))["files"]
    assert [entry["path"] for entry in entries] == expected


def test_inventory_size_counts_the_same_bytes_as_the_digest(tmp_path, monkeypatch):
    tree = tmp_path / "extracted"
    tree.mkdir()
    source = tree / "source.cpp"
    source.write_bytes(b"old")
    output = tmp_path / "inventory.json"
    contents = b"updated source bytes"
    original_open = Path.open

    def open_updated_source(path, mode="r", *args, **kwargs):
        if path == source and mode == "rb":
            path.write_bytes(contents)
        return original_open(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", open_updated_source)
    monkeypatch.setattr(sys, "argv", [str(INVENTORY_SCRIPT), str(tree), "--output", str(output)])

    with pytest.raises(SystemExit) as result:
        runpy.run_path(str(INVENTORY_SCRIPT), run_name="__main__")

    assert result.value.code == 0
    entries = json.loads(output.read_text(encoding="utf-8"))["files"]
    assert entries == [{
        "path": "source.cpp",
        "size": len(contents),
        "sha256": hashlib.sha256(contents).hexdigest(),
    }]


@pytest.mark.skipif(os.name != "posix", reason="requires POSIX directory permissions")
@pytest.mark.parametrize(("mode", "message"), [
    (0, b"cannot scan source tree"),
    (0o400, b"cannot read source file"),
], ids=["unreadable", "unsearchable"])
def test_inventory_preserves_the_manifest_when_directory_access_is_incomplete(tmp_path, mode, message):
    tree = tmp_path / "extracted"
    restricted = tree / "restricted"
    restricted.mkdir(parents=True)
    (restricted / "source.cpp").write_text("int hidden;\n", encoding="utf-8")
    (tree / "visible.cpp").write_text("int visible;\n", encoding="utf-8")
    output = tmp_path / "inventory.json"
    previous = b'{"previous": true}\n'
    output.write_bytes(previous)

    restricted.chmod(mode)
    try:
        if os.access(restricted, os.X_OK) or os.access(restricted, os.R_OK) != bool(mode & 0o400):
            pytest.skip("test filesystem or user does not enforce the directory permissions")
        result = subprocess.run(
            [sys.executable, str(INVENTORY_SCRIPT), str(tree), "--output", str(output)],
            capture_output=True, timeout=15,
        )
    finally:
        restricted.chmod(0o700)

    assert result.returncode == 1, result.stdout + result.stderr
    assert message in result.stderr
    assert b"restricted" in result.stderr
    assert output.read_bytes() == previous


def test_inventory_skips_dangling_symlinks(tmp_path):
    tree = tmp_path / "extracted"
    tree.mkdir()
    (tree / "source.cpp").write_text("int source;\n", encoding="utf-8")
    try:
        (tree / "dangling.cpp").symlink_to("missing.cpp")
    except OSError as error:
        pytest.skip(f"cannot create a symlink: {error}")
    output = tmp_path / "inventory.json"

    subprocess.run(
        [sys.executable, str(INVENTORY_SCRIPT), str(tree), "--output", str(output)],
        check=True, capture_output=True, timeout=15,
    )

    entries = json.loads(output.read_text(encoding="utf-8"))["files"]
    assert [entry["path"] for entry in entries] == ["source.cpp"]


@pytest.mark.parametrize(("extra", "label"), [
    ([], "nov08-elsewhere"),
    (["--root", "extracted"], "extracted"),
], ids=["default", "custom"])
def test_inventory_root_label(tmp_path, extra, label):
    tree = tmp_path / "nov08-elsewhere"
    tree.mkdir()
    (tree / "main.cpp").write_bytes(b"int main;\n")
    output = tmp_path / "inventory.json"

    subprocess.run(
        [sys.executable, str(INVENTORY_SCRIPT), str(tree), "--output", str(output), *extra],
        check=True, capture_output=True, timeout=15,
    )

    assert json.loads(output.read_text(encoding="utf-8"))["root"] == label
