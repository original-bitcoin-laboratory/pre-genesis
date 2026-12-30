import hashlib
import io
import json
import runpy
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

VERIFIER = Path(__file__).resolve().parents[1] / "scripts" / "verify-artifacts.py"
MANIFEST = Path("manifests/LOCAL_SHA256SUMS")


@pytest.fixture
def verification_repo(tmp_path):
    (tmp_path / "scripts").mkdir()
    shutil.copyfile(VERIFIER, tmp_path / "scripts" / VERIFIER.name)
    (tmp_path / "manifests").mkdir()

    hashes = []
    for name, contents in {"first.bin": b"first archive", "second.bin": b"second archive"}.items():
        (tmp_path / name).write_bytes(contents)
        hashes.append((hashlib.sha256(contents).hexdigest(), name))

    registry = {
        "artifacts": [
            {"path": name, "expected": {"sha256": checksum}}
            for checksum, name in hashes
        ]
    }
    (tmp_path / "manifests/EXPECTED_CHECKSUMS.json").write_text(json.dumps(registry), encoding="utf-8")
    expected_manifest = "".join(f"{checksum}  {name}\n" for checksum, name in sorted(hashes))
    return tmp_path, expected_manifest


def run_verifier(root):
    return subprocess.run(
        [sys.executable, str(root / "scripts" / VERIFIER.name)],
        cwd=root,
        capture_output=True,
        encoding="utf-8",
    )


@pytest.mark.parametrize("failure", ["MISSING", "MISMATCH"])
@pytest.mark.parametrize("has_manifest", [False, True])
def test_failed_verification_preserves_manifest(verification_repo, failure, has_manifest):
    root, expected_manifest = verification_repo
    manifest = root / MANIFEST
    if has_manifest:
        manifest.write_text(expected_manifest, encoding="utf-8")
    before = manifest.read_bytes() if has_manifest else None

    archive = root / "second.bin"
    if failure == "MISSING":
        archive.unlink()
    else:
        archive.write_bytes(b"changed archive")

    result = run_verifier(root)

    assert result.returncode == 1, result.stdout + result.stderr
    assert f"{failure} second.bin" in result.stderr
    after = manifest.read_bytes() if manifest.exists() else None
    assert after == before


def test_successful_verification_refreshes_manifest(verification_repo):
    root, expected_manifest = verification_repo
    manifest = root / MANIFEST
    manifest.write_text("previous manifest\n", encoding="utf-8")

    result = run_verifier(root)

    assert result.returncode == 0, result.stdout + result.stderr
    # Bytes, not text: read_text would turn CRLF back into LF and hide the line endings.
    assert manifest.read_bytes() == expected_manifest.encode("utf-8")


@pytest.mark.parametrize("operation", ["stat", "open"])
def test_unreadable_archive_does_not_hide_other_failures(
    verification_repo, monkeypatch, capsys, operation,
):
    root, expected_manifest = verification_repo
    manifest = root / MANIFEST
    manifest.write_text(expected_manifest, encoding="utf-8")
    before = manifest.read_bytes()
    (root / "second.bin").write_bytes(b"changed archive")
    archive = (root / "first.bin").resolve()
    main = runpy.run_path(str(root / "scripts" / VERIFIER.name))["main"]
    original = getattr(Path, operation)

    def deny_archive(path, *args, **kwargs):
        if path == archive:
            raise PermissionError("test archive access denied")
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, operation, deny_archive)

    assert main() == 1
    errors = capsys.readouterr().err
    assert "UNREADABLE first.bin: test archive access denied" in errors
    assert "MISMATCH second.bin sha256" in errors
    assert manifest.read_bytes() == before


def test_manifest_digest_comes_from_the_verified_read(verification_repo, monkeypatch):
    root, expected_manifest = verification_repo
    main = runpy.run_path(str(root / "scripts" / VERIFIER.name))["main"]
    archive = (root / "first.bin").resolve()
    real_open = Path.open
    reads = 0

    def open_with_replacement(path, mode="r", *args, **kwargs):
        nonlocal reads
        if path == archive and mode == "rb":
            reads += 1
            if reads > 1:
                return io.BytesIO(b"replacement archive")
        return real_open(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", open_with_replacement)

    assert main() == 0
    assert (root / MANIFEST).read_bytes() == expected_manifest.encode("utf-8")
    assert reads == 1


@pytest.mark.skipif(sys.platform == "win32" or not shutil.which("make"), reason="requires Make on Unix")
def test_make_verify_uses_configured_python(verification_repo):
    root, expected_manifest = verification_repo
    shutil.copyfile(VERIFIER.parent.parent / "Makefile", root / "Makefile")
    interpreter = root / "selected-python"
    interpreter.write_text(
        f'#!/bin/sh\n: > selected-python-ran\nexec {shlex.quote(sys.executable)} "$@"\n',
        encoding="utf-8",
    )
    interpreter.chmod(0o755)

    result = subprocess.run(
        ["make", "verify", "PYTHON=./selected-python"], cwd=root,
        capture_output=True, encoding="utf-8", timeout=15,
    )

    assert result.returncode == 0, result.stdout + result.stderr
    assert (root / "selected-python-ran").is_file()
    assert (root / MANIFEST).read_bytes() == expected_manifest.encode("utf-8")
