import os
import shutil
import subprocess
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(
    os.name != "posix" or not shutil.which("make") or not shutil.which("bash"),
    reason="requires Bash and Make on Unix",
)
def test_make_fetch_uses_checked_out_archives(tmp_path):
    curl = tmp_path / "curl"
    curl.write_text("#!/bin/sh\nexit 99\n", encoding="utf-8")
    curl.chmod(0o755)

    path = os.environ.get("PATH", os.defpath)
    result = subprocess.run(
        ["make", "fetch"],
        cwd=ROOT,
        env={**os.environ, "PATH": f"{tmp_path}{os.pathsep}{path}"},
        capture_output=True,
        text=True,
        timeout=15,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "exists: " in result.stdout


@pytest.mark.skipif(os.name != "posix" or not shutil.which("bash"), reason="requires Bash on Unix")
@pytest.mark.parametrize(
    ("mode", "status", "downloads"),
    [
        ("overlap", 0, {b"first-complete", b"second-complete"}),
        ("failure", 18, set()),
        ("directory", None, set()),
    ],
)
def test_fetch_staging_keeps_only_complete_downloads(tmp_path, mode, status, downloads):
    repo = tmp_path / "repo"
    scripts = repo / "scripts"
    scripts.mkdir(parents=True)
    shutil.copy2(ROOT / "scripts" / "fetch-artifacts.sh", scripts)
    occupied_output = repo / "artifacts/nov08/bitcoin-nov08.rar"
    curl = tmp_path / "curl"
    curl.write_text(
        """#!/bin/sh
set -eu
while [ "$1" != "--output" ]; do shift; done
target=$2
if [ "$DOWNLOAD_MODE" = failure ]; then
    printf partial > "$target"
    exit 18
fi
if [ "$DOWNLOAD_MODE" = directory ]; then
    mkdir -p "$OCCUPIED_OUTPUT"
    printf complete > "$target"
    exit 0
fi
if [ "${FETCH_NESTED:-}" = yes ]; then
    printf second-complete > "$target"
else
    {
        printf first-
        # Run another fetch while the first download still has its output open.
        FETCH_NESTED=yes bash scripts/fetch-artifacts.sh >&2
        printf complete
    } > "$target"
fi
""",
        encoding="utf-8",
    )
    curl.chmod(0o755)
    path = os.environ.get("PATH", os.defpath)
    result = subprocess.run(
        ["bash", "scripts/fetch-artifacts.sh"],
        cwd=repo,
        env={
            **os.environ,
            "PATH": f"{tmp_path}{os.pathsep}{path}",
            "CDPATH": ".",
            "DOWNLOAD_MODE": mode,
            "OCCUPIED_OUTPUT": str(occupied_output),
        },
        capture_output=True,
        text=True,
        timeout=15,
    )

    if status is None:
        assert result.returncode != 0, result.stdout + result.stderr
        assert occupied_output.is_dir()
    else:
        assert result.returncode == status, result.stdout + result.stderr
    artifacts = repo / "artifacts"
    assert not list(artifacts.rglob("*.part.*"))
    files = [file for file in artifacts.rglob("*") if file.is_file()]
    assert all(file.suffix in (".rar", ".tgz") for file in files)
    assert {file.read_bytes() for file in files} == downloads
