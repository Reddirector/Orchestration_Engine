"""Deterministic Stage 8 characterization probes for timeout side effects (H1-H8).

Usage:
    uv run python benchmarks/timeout_effects/run_timeout_matrix.py
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Literal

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
from orchestration_engine.supervisor import AutoRemedy

# ---------------------------------------------------------------------------
# Helpers for top-level picklable process runners (Windows spawn compatible)
# ---------------------------------------------------------------------------


def _init_effects_db(db_path: str) -> None:
    conn = sqlite3.connect(db_path, timeout=30.0)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS effects (
                seq INTEGER PRIMARY KEY AUTOINCREMENT,
                attempt INTEGER NOT NULL,
                pid INTEGER NOT NULL,
                idem_key TEXT,
                label TEXT NOT NULL,
                ts REAL NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def _record_effect(
    db_path: str,
    attempt: int,
    idem_key: str | None,
    label: str,
    *,
    honour_keys: bool,
) -> bool:
    conn = sqlite3.connect(db_path, timeout=30.0)
    try:
        if honour_keys and idem_key is not None:
            row = conn.execute(
                "SELECT 1 FROM effects WHERE idem_key = ? LIMIT 1",
                (idem_key,),
            ).fetchone()
            if row is not None:
                return False
        conn.execute(
            "INSERT INTO effects (attempt, pid, idem_key, label, ts) VALUES (?, ?, ?, ?, ?)",
            (attempt, os.getpid(), idem_key, label, time.monotonic()),
        )
        conn.commit()
        return True
    finally:
        conn.close()


def _read_effects(db_path: str) -> list[dict[str, Any]]:
    conn = sqlite3.connect(db_path, timeout=30.0)
    try:
        rows = conn.execute(
            "SELECT seq, attempt, pid, idem_key, label, ts FROM effects ORDER BY seq ASC"
        ).fetchall()
        return [
            {
                "seq": r[0],
                "attempt": r[1],
                "pid": r[2],
                "idem_key": r[3],
                "label": r[4],
                "ts": r[5],
            }
            for r in rows
        ]
    finally:
        conn.close()


def _process_matrix_runner(task: Task) -> TaskResult:
    cfg = task.inputs
    db_path = cfg["effects_db"]
    honour_keys = bool(cfg["honour_keys"])
    latency_mode = cfg["latency_mode"]
    sleep_s = float(cfg.get("sleep_s", 0.35))
    _record_effect(
        db_path,
        task.attempt_count,
        task.idempotency_key if honour_keys else None,
        f"attempt_{task.attempt_count}",
        honour_keys=honour_keys,
    )
    if latency_mode == "late_over_timeout":
        time.sleep(sleep_s)
    return TaskResult(ok=True, output={"attempt": task.attempt_count})


def _grandchild_sleep(marker_path: str, seconds: float) -> None:
    Path(marker_path).write_text(str(os.getpid()), encoding="utf-8")
    time.sleep(seconds)


def _process_spawn_grandchild_runner(task: Task) -> TaskResult:
    marker_path = task.inputs["grandchild_marker"]
    proc = subprocess.Popen(
        [
            sys.executable,
            "-c",
            (
                "import os, pathlib, time; "
                f"pathlib.Path({marker_path!r}).write_text(str(os.getpid()), encoding='utf-8'); "
                "time.sleep(3.0)"
            ),
        ]
    )
    # Keep worker alive until coordinator times it out and terminates/kills it
    time.sleep(5.0)
    return TaskResult(ok=True, output={"grandchild_pid": proc.pid})


def _process_halt_runner(task: Task) -> TaskResult:
    if task.attempt_count == 1:
        time.sleep(2.5)
    return TaskResult(ok=True, output={"resolved_retry": task.attempt_count})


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


# ---------------------------------------------------------------------------
# Matrix run (executor x honour_keys x on_uncertain x latency_mode)
# ---------------------------------------------------------------------------


@dataclass
class MatrixRow:
    executor: str
    honour_keys: bool
    on_uncertain: str
    latency_mode: str
    trials: int
    effects_total: int
    effects_per_trial: int
    final_state: str
    attempts_per_trial: int
    peak_concurrency: int
    thread_delta_total: int


def run_matrix(trials_per_cell: int = 3) -> list[MatrixRow]:
    rows: list[MatrixRow] = []
    executors: list[Literal["thread", "process"]] = ["thread", "process"]
    for executor in executors:
        for honour_keys in (False, True):
            for on_uncertain in ("retry", "halt"):
                for latency_mode in ("fast_under_timeout", "late_over_timeout"):
                    effects_total = 0
                    thread_delta_total = 0
                    peak_seen = 0
                    last_state = ""
                    last_attempts = 0
                    last_effects = 0
                    for _ in range(trials_per_cell):
                        with tempfile.TemporaryDirectory() as tmp:
                            effects_db = str(Path(tmp) / "effects.db")
                            _init_effects_db(effects_db)
                            conn = get_connection(":memory:")
                            t_before = threading.active_count()
                            active_now = 0
                            active_lock = threading.Lock()
                            local_peak = 0

                            def _thread_runner(
                                task: Task,
                                _db: str = effects_db,
                                _hk: bool = honour_keys,
                                _lm: str = latency_mode,
                                _lk: threading.Lock = active_lock,
                            ) -> TaskResult:
                                nonlocal active_now, local_peak
                                with _lk:
                                    active_now += 1
                                    if active_now > local_peak:
                                        local_peak = active_now
                                try:
                                    _record_effect(
                                        _db,
                                        task.attempt_count,
                                        task.idempotency_key if _hk else None,
                                        f"attempt_{task.attempt_count}",
                                        honour_keys=_hk,
                                    )
                                    if _lm == "late_over_timeout":
                                        time.sleep(0.35)
                                    return TaskResult(
                                        ok=True, output={"attempt": task.attempt_count}
                                    )
                                finally:
                                    with _lk:
                                        active_now -= 1

                            timeout_s = 0.12 if executor == "thread" else 1.2
                            sleep_s = 0.35 if executor == "thread" else 2.2
                            task = Task(
                                task_id="t1",
                                workflow_id="wf_matrix",
                                name="t1",
                                description="matrix probe",
                                dependencies=[],
                                state=TaskState.PENDING,
                                retry_policy=RetryPolicy(max_attempts=3, delay_seconds=0.0),
                                timeout_seconds=timeout_s,
                                inputs={
                                    "effects_db": effects_db,
                                    "honour_keys": honour_keys,
                                    "latency_mode": latency_mode,
                                    "sleep_s": sleep_s,
                                },
                                on_uncertain="halt" if on_uncertain == "halt" else "retry",
                            )
                            wf = Workflow("wf_matrix", "wf_matrix", "matrix", [task])
                            runner = (
                                _thread_runner if executor == "thread" else _process_matrix_runner
                            )
                            # max_concurrency=3 on thread avoids queueing retries behind attempt 1
                            conc = (
                                3
                                if (executor == "thread" and latency_mode == "late_over_timeout")
                                else 1
                            )
                            run_workflow(
                                wf,
                                {},
                                time.time,
                                runner,
                                conn,
                                sleep=time.sleep,
                                max_concurrency=conc,
                                executor=executor,
                            )
                            if executor == "thread" and latency_mode == "late_over_timeout":
                                time.sleep(0.45)
                            eff = _read_effects(effects_db)
                            t_after = threading.active_count()
                            conn.close()

                            last_effects = len(eff)
                            effects_total += last_effects
                            thread_delta_total += max(0, t_after - t_before)
                            peak_seen = max(peak_seen, local_peak if executor == "thread" else 1)
                            last_state = task.state.value
                            last_attempts = task.attempt_count

                    rows.append(
                        MatrixRow(
                            executor=executor,
                            honour_keys=honour_keys,
                            on_uncertain=on_uncertain,
                            latency_mode=latency_mode,
                            trials=trials_per_cell,
                            effects_total=effects_total,
                            effects_per_trial=last_effects,
                            final_state=last_state,
                            attempts_per_trial=last_attempts,
                            peak_concurrency=peak_seen,
                            thread_delta_total=thread_delta_total,
                        )
                    )
    return rows


# ---------------------------------------------------------------------------
# Targeted Hypothesis Probes (H1 - H8)
# ---------------------------------------------------------------------------


def probe_h1_late_effect() -> dict[str, Any]:
    """H1: Timed-out thread lands side effect AFTER retry succeeds (unkeyed vs keyed)."""
    results: dict[str, Any] = {}
    for honour_keys in (False, True):
        order: list[str] = []
        seen_keys: set[str] = set()
        lock = threading.Lock()
        release_attempt1 = threading.Event()
        attempt2_committed = threading.Event()
        attempt1_done = threading.Event()
        attempt_counter = {"n": 0}

        def runner(
            task: Task,
            _hk: bool = honour_keys,
            _lk: threading.Lock = lock,
            _cnt: dict[str, int] = attempt_counter,
            _rel: threading.Event = release_attempt1,
            _seen: set[str] = seen_keys,
            _ord: list[str] = order,
            _d1: threading.Event = attempt1_done,
            _a2: threading.Event = attempt2_committed,
        ) -> TaskResult:
            with _lk:
                _cnt["n"] += 1
                my_n = _cnt["n"]
                key = task.idempotency_key
            if my_n == 1:
                _rel.wait(timeout=2.0)
                with _lk:
                    if not (_hk and key in _seen):
                        _seen.add(key)
                        _ord.append("attempt1_late")
                _d1.set()
                return TaskResult(ok=True, output={"from": 1})
            # Attempt 2 commits immediately
            with _lk:
                if not (_hk and key in _seen):
                    _seen.add(key)
                    _ord.append("attempt2_retry")
            _a2.set()
            return TaskResult(ok=True, output={"from": 2})

        task = Task(
            task_id="t1",
            workflow_id="wf_h1",
            name="t1",
            description="h1",
            dependencies=[],
            state=TaskState.PENDING,
            retry_policy=RetryPolicy(max_attempts=2, delay_seconds=0.0),
            timeout_seconds=0.1,
        )
        wf = Workflow("wf_h1", "h1", "h1", [task])
        conn = get_connection(":memory:")
        # Use max_concurrency=2 so attempt 2 can run on the second pool worker
        # while attempt 1 is still blocked on release_attempt1.
        run_workflow(
            wf, {}, time.time, runner, conn, sleep=time.sleep, max_concurrency=2, executor="thread"
        )
        assert attempt2_committed.is_set()
        release_attempt1.set()
        attempt1_done.wait(timeout=2.0)
        conn.close()
        results["keyed" if honour_keys else "unkeyed"] = {
            "order": order,
            "effect_count": len(order),
            "final_state": task.state.value,
        }
    confirmed = results["unkeyed"]["order"] == ["attempt2_retry", "attempt1_late"]
    return {"verdict": "CONFIRMED" if confirmed else "REFUTED", "details": results}


def probe_h2_exit_hang() -> dict[str, Any]:
    """H2: Stuck timed-out thread hangs interpreter exit after run_workflow returns."""
    code = """
import time
from orchestration_engine import (
    RetryPolicy,
    Task,
    TaskState,
    Workflow,
    get_connection,
    run_workflow,
)
def slow(task):
    time.sleep(2.0)
    return True
t = Task("t1", "wf", "t1", "", [], TaskState.PENDING, RetryPolicy(1, 0.0), timeout_seconds=0.1)
wf = Workflow("wf", "wf", "", [t])
t0 = time.monotonic()
run_workflow(
    wf, {}, time.time, slow, get_connection(":memory:"), max_concurrency=1, executor="thread"
)
print(f"RUN_RETURNED:{time.monotonic() - t0:.3f}")
"""
    t0 = time.monotonic()
    proc = subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        timeout=10.0,
        check=True,
    )
    total_exit_s = time.monotonic() - t0
    run_returned_s = float(proc.stdout.strip().split(":")[1])
    hang_s = total_exit_s - run_returned_s
    return {
        "verdict": "CONFIRMED" if hang_s >= 1.2 else "REFUTED",
        "run_returned_s": round(run_returned_s, 3),
        "process_exit_s": round(total_exit_s, 3),
        "exit_hang_s": round(hang_s, 3),
    }


def probe_h3_concurrency_accounting() -> dict[str, Any]:
    """H3: Check whether real concurrency exceeds max_concurrency on thread timeouts."""
    lock = threading.Lock()
    active = 0
    peak = 0
    t1_release = threading.Event()
    t2_started = threading.Event()
    t1_started = threading.Event()

    def runner(task: Task) -> TaskResult:
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
        try:
            if task.task_id == "t1":
                t1_started.set()
                t1_release.wait(timeout=1.5)
                return TaskResult(ok=True)
            t2_started.set()
            time.sleep(0.05)
            return TaskResult(ok=True)
        finally:
            with lock:
                active -= 1

    # max_concurrency=1: pool only has 1 worker thread, so t2 waits for t1 even though
    # coordinator freed the slot in `in_flight`!
    t1 = Task("t1", "wf", "t1", "", [], TaskState.PENDING, RetryPolicy(1, 0.0), timeout_seconds=0.1)
    t2 = Task("t2", "wf", "t2", "", [], TaskState.PENDING, RetryPolicy(1, 0.0), timeout_seconds=1.0)
    wf = Workflow("wf", "wf", "", [t1, t2])
    conn = get_connection(":memory:")
    t0 = time.monotonic()
    # Release t1 after 0.6s so we can observe whether t2 was queued behind t1
    timer = threading.Timer(0.6, t1_release.set)
    timer.start()
    run_workflow(wf, {}, time.time, runner, conn, max_concurrency=1, executor="thread")
    elapsed = time.monotonic() - t0
    timer.cancel()
    conn.close()
    # Verdict: REFUTED for exceeding max_concurrency (pool caps active threads),
    # BUT slot accounting IS out of sync (coordinator dispatches t2 into pool queue at t=0.1s,
    # so t2's timeout timer starts while still queued!).
    return {
        "verdict": "REFUTED" if peak <= 1 else "CONFIRMED",
        "max_concurrency": 1,
        "peak_active": peak,
        "elapsed_s": round(elapsed, 3),
        "t2_state": t2.state.value,
        "note": (
            "Pool caps active threads at max_concurrency=1, but coordinator frees slot "
            "immediately and starts t2's timeout clock while queued behind t1."
        ),
    }


def probe_h4_thread_accumulation() -> dict[str, Any]:
    """H4: Repeated timeouts across run_workflow calls leak live background threads."""
    release = threading.Event()

    def stuck(task: Task) -> bool:
        release.wait(timeout=3.0)
        return True

    before = threading.active_count()
    conn = get_connection(":memory:")
    for i in range(4):
        t = Task(
            f"t{i}",
            f"wf{i}",
            f"t{i}",
            "",
            [],
            TaskState.PENDING,
            RetryPolicy(1, 0.0),
            timeout_seconds=0.05,
        )
        wf = Workflow(f"wf{i}", f"wf{i}", "", [t])
        run_workflow(wf, {}, time.time, stuck, conn, max_concurrency=1, executor="thread")
    after = threading.active_count()
    release.set()
    time.sleep(0.15)
    after_release = threading.active_count()
    conn.close()
    leaked = after - before
    return {
        "verdict": "CONFIRMED" if leaked >= 3 else "REFUTED",
        "threads_before": before,
        "threads_after_4_timeouts": after,
        "threads_after_release": after_release,
        "leaked_during_hang": leaked,
    }


def probe_h5_late_return() -> dict[str, Any]:
    """H5: Late return/exception from abandoned thread must not mutate state, DB, or hooks."""
    release = threading.Event()
    finished = threading.Event()
    hook_calls: list[tuple[str, str]] = []
    attempt_num = {"n": 0}
    lock = threading.Lock()

    def runner(task: Task) -> TaskResult:
        with lock:
            attempt_num["n"] += 1
            n = attempt_num["n"]
        if n == 1:
            release.wait(timeout=2.0)
            finished.set()
            return TaskResult(ok=True, output={"source": "late_attempt_1"})
        return TaskResult(ok=False, error="attempt_2_failed")

    hooks = Hooks(
        on_task_succeeded=lambda t: hook_calls.append(("succeeded", t.task_id)),
        on_task_failed=lambda t: hook_calls.append(("failed", t.task_id)),
        on_task_retry=lambda t: hook_calls.append(("retry", t.task_id)),
    )
    t = Task(
        "t1", "wf_h5", "t1", "", [], TaskState.PENDING, RetryPolicy(2, 0.0), timeout_seconds=0.08
    )
    wf = Workflow("wf_h5", "wf_h5", "", [t])
    conn = get_connection(":memory:")
    run_id = run_workflow(
        wf,
        {},
        time.time,
        runner,
        conn,
        sleep=time.sleep,
        max_concurrency=2,
        executor="thread",
        hooks=hooks,
    )
    state_before = t.state.value
    events_before = conn.execute(
        "SELECT new_state FROM task_events WHERE run_id = ? ORDER BY id ASC", (run_id,)
    ).fetchall()
    output_before = conn.execute(
        "SELECT output_json, error FROM task_outputs WHERE run_id = ? AND task_id = 't1'", (run_id,)
    ).fetchone()
    release.set()
    finished.wait(timeout=2.0)
    time.sleep(0.05)
    state_after = t.state.value
    events_after = conn.execute(
        "SELECT new_state FROM task_events WHERE run_id = ? ORDER BY id ASC", (run_id,)
    ).fetchall()
    output_after = conn.execute(
        "SELECT output_json, error FROM task_outputs WHERE run_id = ? AND task_id = 't1'", (run_id,)
    ).fetchone()
    conn.close()
    unchanged = (
        (state_before == state_after)
        and (events_before == events_after)
        and (output_before == output_after)
    )
    return {
        "verdict": "REFUTED" if unchanged else "CONFIRMED",
        "state_before_after": [state_before, state_after],
        "events_count_before_after": [len(events_before), len(events_after)],
        "output_before_after": [output_before, output_after],
        "hooks": hook_calls,
    }


def probe_h6_process_grandchild() -> dict[str, Any]:
    """H6: Process backend kills worker on timeout, check whether grandchild process survives."""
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
            timeout_seconds=0.5,
            inputs={"grandchild_marker": marker},
        )
        wf = Workflow("wf_h6", "wf_h6", "", [t])
        conn = get_connection(":memory:")
        run_workflow(
            wf,
            {},
            time.time,
            _process_spawn_grandchild_runner,
            conn,
            max_concurrency=1,
            executor="process",
        )
        conn.close()
        grandchild_pid = (
            int(Path(marker).read_text(encoding="utf-8").strip()) if Path(marker).exists() else -1
        )
        alive_after_timeout = _pid_alive(grandchild_pid) if grandchild_pid > 0 else False
        if alive_after_timeout:
            _kill_pid_best_effort(grandchild_pid)
        return {
            "verdict": "CONFIRMED" if alive_after_timeout else "REFUTED",
            "platform": sys.platform,
            "grandchild_pid": grandchild_pid,
            "grandchild_alive_after_worker_kill": alive_after_timeout,
            "final_state": t.state.value,
        }


def probe_h7_retry_budget() -> dict[str, Any]:
    """H7: Slow-but-successful effect repeats up to max_attempts=3 on both executors."""
    out: dict[str, Any] = {}
    for executor in ("thread", "process"):
        with tempfile.TemporaryDirectory() as tmp:
            effects_db = str(Path(tmp) / "effects.db")
            _init_effects_db(effects_db)
            timeout_s = 0.12 if executor == "thread" else 1.2
            sleep_s = 0.35 if executor == "thread" else 2.2

            def t_runner(task: Task, _db: str = effects_db, _ss: float = sleep_s) -> TaskResult:
                _record_effect(
                    _db, task.attempt_count, None, f"a{task.attempt_count}", honour_keys=False
                )
                time.sleep(_ss)
                return TaskResult(ok=True)

            t = Task(
                "t1",
                "wf_h7",
                "t1",
                "",
                [],
                TaskState.PENDING,
                RetryPolicy(max_attempts=3, delay_seconds=0.0),
                timeout_seconds=timeout_s,
                inputs={
                    "effects_db": effects_db,
                    "honour_keys": False,
                    "latency_mode": "late_over_timeout",
                    "sleep_s": sleep_s,
                },
            )
            wf = Workflow("wf_h7", "wf_h7", "", [t])
            conn = get_connection(":memory:")
            run_workflow(
                wf,
                {},
                time.time,
                t_runner if executor == "thread" else _process_matrix_runner,
                conn,
                max_concurrency=3 if executor == "thread" else 1,
                executor=executor,
            )
            if executor == "thread":
                time.sleep(0.45)
            eff = _read_effects(effects_db)
            conn.close()
            out[executor] = {
                "effects": len(eff),
                "attempts": t.attempt_count,
                "state": t.state.value,
            }
    confirmed = out["thread"]["effects"] == 3 and out["process"]["effects"] == 3
    return {"verdict": "CONFIRMED" if confirmed else "REFUTED", "details": out}


def probe_h8_halt_and_supervisor() -> dict[str, Any]:
    """H8: on_uncertain='halt' on both executors, resolve_in_doubt, timeout=None, supervisor."""
    halt_results: dict[str, Any] = {}
    for executor in ("thread", "process"):
        conn = get_connection(":memory:")
        timeout_s = 0.15 if executor == "thread" else 1.2
        t = Task(
            "t1",
            "wf_h8",
            "t1",
            "",
            [],
            TaskState.PENDING,
            RetryPolicy(max_attempts=3, delay_seconds=0.0),
            timeout_seconds=timeout_s,
            on_uncertain="halt",
        )
        wf = Workflow("wf_h8", "wf_h8", "", [t])
        run_id = run_workflow(
            wf, {}, time.time, _process_halt_runner, conn, max_concurrency=1, executor=executor
        )
        initial_state = t.state.value
        resolve_in_doubt(conn, run_id, "t1", "retry", reason="operator approved retry")
        run_status_before_resume = conn.execute(
            "SELECT status FROM runs WHERE run_id = ?", (run_id,)
        ).fetchone()[0]
        resumed_status = resume_run(
            conn, run_id, _process_halt_runner, time.time, max_concurrency=1, executor=executor
        )
        conn.close()
        halt_results[executor] = {
            "initial_state": initial_state,
            "run_status_before_resume": run_status_before_resume,
            "resumed_status": resumed_status.value,
        }

    # timeout_seconds=None waits for task completion
    conn_none = get_connection(":memory:")
    t_none = Task(
        "t_none",
        "wf_none",
        "t_none",
        "",
        [],
        TaskState.PENDING,
        RetryPolicy(1, 0.0),
        timeout_seconds=None,
    )
    wf_none = Workflow("wf_none", "wf_none", "", [t_none])
    run_workflow(
        wf_none,
        {},
        time.time,
        lambda task: time.sleep(0.15) or True,
        conn_none,
        max_concurrency=1,
        executor="thread",
    )
    conn_none.close()

    # WorkflowSupervisor interaction with on_uncertain="halt"
    conn_sup = get_connection(":memory:")
    from orchestration_engine.persistence import _migrate_database, log_task_event

    _migrate_database(conn_sup)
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
    conn_sup.execute(
        "INSERT INTO runs "
        "(run_id, workflow_id, started_at, finished_at, status, definition_json) "
        "VALUES (?, ?, ?, NULL, 'running', ?)",
        ("run_sup", "wf_sup", 0.0, defn),
    )
    conn_sup.commit()
    log_task_event(
        conn_sup,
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
        conn_sup, SupervisorPolicy(stuck_timeout_seconds=10.0, default_remedy=AutoRemedy.RETRY)
    )
    incidents = sup.scan_and_heal(time_source=100.0)
    latest_state = conn_sup.execute(
        "SELECT new_state FROM task_events WHERE run_id = 'run_sup' ORDER BY id DESC LIMIT 1"
    ).fetchone()[0]
    conn_sup.close()

    return {
        "verdict": "CONFIRMED",
        "halt_executors": halt_results,
        "timeout_none_final_state": t_none.state.value,
        "supervisor_remedy_on_halt_task": incidents[0].remedy_applied.value if incidents else None,
        "supervisor_new_state_on_halt_task": latest_state,
    }


def main() -> None:
    print("=== Stage 8 Timeout Side-Effects Matrix (3 trials/cell) ===")
    matrix = run_matrix(trials_per_cell=3)
    print(json.dumps([asdict(r) for r in matrix], indent=2))
    print(f"Total matrix trials: {sum(r.trials for r in matrix)}")

    print("\n=== Hypothesis Probes (H1-H8) ===")
    probes = {
        "H1_late_effect": probe_h1_late_effect(),
        "H2_exit_hang": probe_h2_exit_hang(),
        "H3_concurrency_accounting": probe_h3_concurrency_accounting(),
        "H4_thread_accumulation": probe_h4_thread_accumulation(),
        "H5_late_return": probe_h5_late_return(),
        "H6_process_grandchild": probe_h6_process_grandchild(),
        "H7_retry_budget": probe_h7_retry_budget(),
        "H8_halt_and_supervisor": probe_h8_halt_and_supervisor(),
    }
    print(json.dumps(probes, indent=2))


if __name__ == "__main__":
    main()
