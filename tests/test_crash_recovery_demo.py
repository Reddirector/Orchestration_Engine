from __future__ import annotations

import subprocess
import sys
from pathlib import Path


def test_crash_recovery_demo_exits_zero() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    demo_script = repo_root / "examples" / "crash_recovery_demo.py"
    proc = subprocess.run(
        [sys.executable, str(demo_script)],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert proc.returncode == 0, f"stdout:\n{proc.stdout}\nstderr:\n{proc.stderr}"
    assert "Final Run Status: succeeded" in proc.stdout
    assert "| extract | succeeded | succeeded | 1 |" in proc.stdout
