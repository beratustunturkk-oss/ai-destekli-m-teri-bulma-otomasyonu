"""Regression: setup must work on Windows terminals with a non-Turkish locale."""

import os
from pathlib import Path
import subprocess
import sys


def test_prerequisite_check_handles_legacy_stdout_encoding():
    root = Path(__file__).resolve().parent.parent
    result = subprocess.run(
        [sys.executable, str(root / "scripts" / "setup_local.py"), "--check"],
        cwd=root,
        env={**os.environ, "PYTHONIOENCODING": "cp1252"},
        capture_output=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stderr.decode("utf-8", errors="replace")
    assert "hazır" in result.stdout.decode("utf-8")
