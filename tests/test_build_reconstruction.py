import os
import shutil
import subprocess
from pathlib import Path

import pytest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build-reconstruction.sh"


@pytest.mark.skipif(os.name != "posix" or not shutil.which("bash"), reason="requires Bash on Unix")
@pytest.mark.parametrize(
    ("diagnostic", "compiler_status", "status"),
    [
        ("main.cpp:1:10: fatal error: headers.h: No such file or directory", 1, 0),
        ("main.cpp:1:10: fatal error: 'headers.h' file not found", 1, 0),
        ("main.cpp:1:10: fatal error: headers.h: Permission denied", 1, 1),
        ("", 0, 1),
        ("", None, 2),
    ],
    ids=["gcc-missing-header", "clang-missing-header", "permissions", "compiles", "no-compiler"],
)
def test_build_reconstruction_requires_a_missing_header_diagnostic(
    tmp_path, diagnostic, compiler_status, status,
):
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    shutil.copy2(SCRIPT, scripts)
    source = tmp_path / "extracted"
    source.mkdir()
    (source / "main.cpp").write_text('#include "headers.h"\n', encoding="utf-8")
    (source / "main.h").touch()

    compiler = tmp_path / "compiler"
    if compiler_status is not None:
        compiler.write_text(
            '#!/bin/sh\nprintf "%s\\n" "$DIAGNOSTIC" >&2\nexit "$COMPILER_STATUS"\n',
            encoding="utf-8",
        )
        compiler.chmod(0o755)
    result = subprocess.run(
        ["bash", f"scripts/{SCRIPT.name}"],
        cwd=tmp_path,
        env={
            **os.environ,
            "CDPATH": ".",
            "GXX": str(compiler),
            "DIAGNOSTIC": diagnostic,
            "COMPILER_STATUS": str(compiler_status),
        },
        capture_output=True,
        text=True,
        timeout=15,
    )

    log = result.stdout + result.stderr
    assert result.returncode == status, log
    assert ("RESULT: confirmed" in result.stdout) == (status == 0)
    if compiler_status is None:
        assert "was not found" in result.stderr
    elif diagnostic:
        assert diagnostic in log
    assert sorted(path.name for path in scripts.iterdir()) == [SCRIPT.name]
