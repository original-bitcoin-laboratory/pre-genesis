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
