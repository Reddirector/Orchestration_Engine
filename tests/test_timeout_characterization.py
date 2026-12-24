"""Stage 8 characterization tests for timeout side effects (H1-H8)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from orchestration_engine import (
    Hooks,
    RetryPolicy,
    SupervisorPolicy,
    Task,
    TaskResult,
    TaskState,
    Workflow,
    WorkflowSupervisor,
    get_connection,
    resolve_in_doubt,
    resume_run,
    run_workflow,
)
from orchestration_engine.persistence import _migrate_database, log_task_event
from orchestration_engine.supervisor import AutoRemedy


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if sys.platform == "win32":
        import ctypes

        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        STILL_ACTIVE = 259
        handle = ctypes.windll.kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            if ctypes.windll.kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return code.value == STILL_ACTIVE
            return False
        finally:
            ctypes.windll.kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


def _kill_pid_best_effort(pid: int) -> None:
    if pid <= 0:
        return
    if sys.platform == "win32":
        subprocess.run(
            ["taskkill", "/F", "/PID", str(pid)],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    else:
        import signal

        try:
            os.kill(pid, signal.SIGKILL)
        except OSError:
            pass


def _spawn_grandchild_runner(task: Task) -> TaskResult:
    marker_path = task.inputs["grandchild_marker"]
    subprocess.Popen(
        [
            sys.executable,
            "-c",
            (
                "import os, pathlib, time; "
                f"pathlib.Path({marker_path!r}).write_text(str(os.getpid()), encoding='utf-8'); "
                "time.sleep(5.0)"
            ),
        ]
    )
    time.sleep(5.0)
    return TaskResult(ok=True)


def _halt_timeout_runner(task: Task) -> TaskResult:
    if task.attempt_count == 1:
        time.sleep(2.5)
    return TaskResult(ok=True, output={"attempt": task.attempt_count})


def test_h1_late_effect_unkeyed_vs_keyed() -> None:
    """H1: Timed-out thread lands effect after retry on unkeyed service; keyed dedupes."""
    for honour_keys, expected in (
        (False, ["attempt2_retry", "attempt1_late"]),
        (True, ["attempt2_retry"]),
    ):
        order: list[str] = []
        seen: set[str] = set()
        lock = threading.Lock()
        release = threading.Event()
        done1 = threading.Event()
        count = {"n": 0}

        def runner(
            task: Task,
            _hk: bool = honour_keys,
            _ord: list[str] = order,
            _seen: set[str] = seen,
            _lk: threading.Lock = lock,
            _rel: threading.Event = release,
            _d1: threading.Event = done1,
            _cnt: dict[str, int] = count,
        ) -> TaskResult:
            with _lk:
                _cnt["n"] += 1
                n = _cnt["n"]
                key = task.idempotency_key
            if n == 1:
                _rel.wait(timeout=2.0)
                with _lk:
                    if not (_hk and key in _seen):
                        _seen.add(key)
                        _ord.append("attempt1_late")
                _d1.set()
                return TaskResult(ok=True)
            with _lk:
                if not (_hk and key in _seen):
                    _seen.add(key)
                    _ord.append("attempt2_retry")
            return TaskResult(ok=True)

        t = Task(
            "t1",
            "wf_h1",
            "t1",
            "",
            [],
            TaskState.PENDING,
            RetryPolicy(2, 0.0),
            timeout_seconds=0.08,
        )
        wf = Workflow("wf_h1", "wf_h1", "", [t])
        conn = get_connection(":memory:")
        run_workflow(wf, {}, time.time, runner, conn, max_concurrency=2, executor="thread")
        release.set()
        assert done1.wait(timeout=2.0)
        conn.close()
        assert order == expected


def test_h5_late_return_does_not_mutate_state_db_or_hooks() -> None:
    """H5: Abandoned thread returning ok=True after retry failure is ignored."""
    release = threading.Event()
    done1 = threading.Event()
    hooks_seen: list[str] = []
    count = {"n": 0}
    lock = threading.Lock()

    def runner(task: Task) -> TaskResult:
        with lock:
            count["n"] += 1
            n = count["n"]
        if n == 1:
            release.wait(timeout=2.0)
            done1.set()
            return TaskResult(ok=True, output={"late": True})
        return TaskResult(ok=False, error="attempt2_failed")

    hooks = Hooks(
        on_task_succeeded=lambda _t: hooks_seen.append("succeeded"),
        on_task_failed=lambda _t: hooks_seen.append("failed"),
        on_task_retry=lambda _t: hooks_seen.append("retry"),
    )
    t = Task(
        "t1", "wf_h5", "t1", "", [], TaskState.PENDING, RetryPolicy(2, 0.0), timeout_seconds=0.08
    )
    wf = Workflow("wf_h5", "wf_h5", "", [t])
    conn = get_connection(":memory:")
    run_id = run_workflow(
        wf, {}, time.time, runner, conn, max_concurrency=2, executor="thread", hooks=hooks
    )
    events_before = conn.execute(
        "SELECT new_state FROM task_events WHERE run_id = ? ORDER BY id ASC", (run_id,)
    ).fetchall()
    release.set()
    assert done1.wait(timeout=2.0)
    time.sleep(0.05)
    events_after = conn.execute(
        "SELECT new_state FROM task_events WHERE run_id = ? ORDER BY id ASC", (run_id,)
    ).fetchall()
    conn.close()
    assert t.state == TaskState.FAILED
    assert events_before == events_after
    assert hooks_seen == ["retry", "failed"]


def test_h6_process_timeout_kills_grandchild() -> None:
    """H6 fix: Timed-out process worker terminates its spawned grandchild process."""
    with tempfile.TemporaryDirectory() as tmp:
        marker = str(Path(tmp) / "grandchild.pid")
        t = Task(
            "t1",
            "wf_h6",
            "t1",
            "",
            [],
            TaskState.PENDING,
            RetryPolicy(1, 0.0),
            timeout_seconds=1.2,
            inputs={"grandchild_marker": marker},
        )
        wf = Workflow("wf_h6", "wf_h6", "", [t])
        conn = get_connection(":memory:")
        run_workflow(
            wf, {}, time.time, _spawn_grandchild_runner, conn, max_concurrency=1, executor="process"
        )
        conn.close()
        assert Path(marker).exists(), "grandchild should have started before timeout"
        grandchild_pid = int(Path(marker).read_text(encoding="utf-8").strip())
        # Give OS a brief moment to finalize process termination
        time.sleep(0.2)
        alive = _pid_alive(grandchild_pid)
        if alive:
            _kill_pid_best_effort(grandchild_pid)
        assert not alive, f"grandchild pid {grandchild_pid} survived worker timeout kill"


def test_h8_halt_and_resolve_in_doubt_thread_and_process() -> None:
    """H8: on_uncertain='halt' reaches IN_DOUBT on timeout and resumes cleanly after resolve."""
    for executor in ("thread", "process"):
        conn = get_connection(":memory:")
        timeout_s = 0.12 if executor == "thread" else 1.2
        t = Task(
            "t1",
            "wf_h8",
            "t1",
            "",
            [],
            TaskState.PENDING,
            RetryPolicy(3, 0.0),
            timeout_seconds=timeout_s,
            on_uncertain="halt",
        )
        wf = Workflow("wf_h8", "wf_h8", "", [t])
        run_id = run_workflow(
            wf,
            {},
            time.time,
            _halt_timeout_runner,
            conn,
            max_concurrency=1,
            executor="thread" if executor == "thread" else "process",
        )
        assert t.state == TaskState.IN_DOUBT
        resolve_in_doubt(conn, run_id, "t1", "retry", reason="approved")
        status = resume_run(
            conn,
            run_id,
            _halt_timeout_runner,
            time.time,
            max_concurrency=1,
            executor="thread" if executor == "thread" else "process",
        )
        conn.close()
        assert status.value == "succeeded"


def test_h8_supervisor_respects_on_uncertain_halt() -> None:
    """H8 fix: WorkflowSupervisor must halt IN_DOUBT tasks instead of auto-retrying."""
    conn = get_connection(":memory:")
    _migrate_database(conn)
    defn = json.dumps(
        {
            "workflow_id": "wf_sup",
            "name": "wf_sup",
            "description": "",
            "default_timeout_seconds": None,
            "tasks": [
                {
                    "task_id": "t_halt",
                    "name": "t_halt",
                    "description": "",
                    "dependencies": [],
                    "retry_policy": {"max_attempts": 3, "delay_seconds": 0.0},
                    "timeout_seconds": 1.0,
                    "inputs": {},
                    "on_uncertain": "halt",
                }
            ],
        }
    )
    conn.execute(
        "INSERT INTO runs (run_id, workflow_id, started_at, finished_at, status, definition_json) "
        "VALUES (?, ?, ?, NULL, 'running', ?)",
        ("run_sup", "wf_sup", 0.0, defn),
    )
    conn.commit()
    log_task_event(
        conn,
        task_id="t_halt",
        old_state="ready",
        new_state="running",
        timestamp=0.0,
        attempt_count=1,
        workflow_id="wf_sup",
        run_id="run_sup",
        next_retry_at=None,
        error=None,
    )
    sup = WorkflowSupervisor(
        conn, SupervisorPolicy(stuck_timeout_seconds=10.0, default_remedy=AutoRemedy.RETRY)
    )
    incidents = sup.scan_and_heal(time_source=100.0)
    latest_state = conn.execute(
        "SELECT new_state FROM task_events WHERE run_id = 'run_sup' ORDER BY id DESC LIMIT 1"
    ).fetchone()[0]
    run_status = conn.execute("SELECT status FROM runs WHERE run_id = 'run_sup'").fetchone()[0]
    conn.close()
    assert len(incidents) == 1
    assert latest_state == "in_doubt"
    assert run_status == "failed"
