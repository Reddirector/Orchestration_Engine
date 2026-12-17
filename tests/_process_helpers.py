from __future__ import annotations

import ctypes
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
STILL_ACTIVE = 259


def is_pid_alive(pid: int) -> bool:
    if sys.platform == "win32":
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return False
        try:
            exit_code = ctypes.c_ulong()
            if kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return bool(exit_code.value == STILL_ACTIVE)
            return False
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _wait_pid_dead(pid: int, timeout: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not is_pid_alive(pid):
            return True
        time.sleep(0.02)
    return not is_pid_alive(pid)


def kill_process_tree(proc: subprocess.Popen[bytes] | subprocess.Popen[str]) -> None:
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], check=True)
    else:
        os.killpg(proc.pid, signal.SIGKILL)
    proc.wait(timeout=5.0)


def run_until_marker_and_kill(child_code: str, marker: Path, timeout: float = 10.0) -> None:
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(["src", ".", "tests"])
    proc = subprocess.Popen(
        [sys.executable, "-c", child_code],
        env=env,
        start_new_session=(sys.platform != "win32"),
    )
    try:
        deadline = time.perf_counter() + timeout
        worker_pid: int | None = None
        while True:
            if marker.exists():
                try:
                    text = marker.read_text(encoding="utf-8").strip()
                    if text:
                        worker_pid = int(text)
                        break
                except PermissionError:
                    pass
            if proc.poll() is not None:
                raise RuntimeError(f"Child exited early: {proc.returncode}")
            if time.perf_counter() > deadline:
                raise TimeoutError("Timed out waiting for marker")
            time.sleep(0.02)
        kill_process_tree(proc)
        assert _wait_pid_dead(proc.pid), f"Engine pid {proc.pid} still alive"
        assert worker_pid is not None and _wait_pid_dead(worker_pid), (
            f"Worker pid {worker_pid} still alive"
        )
    finally:
        if proc.poll() is None:
            kill_process_tree(proc)
