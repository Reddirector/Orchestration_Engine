from __future__ import annotations

import ctypes
import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

from orchestration_engine import (
    RetryPolicy,
    Task,
    TaskState,
    Workflow,
    get_connection,
    resume_run,
    run_workflow,
)

TRIALS = 20
MAX_ATTEMPTS = 3
RETRY_DELAY_SECONDS = 0.05
TIMEOUT_SECONDS = 0.5
SLEEP_PAST_TIMEOUT_SECONDS = 5.0
PRE_KILL_SLEEP_SECONDS = 10.0

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
SYNCHRONIZE = 0x00100000
STILL_ACTIVE = 259


def _init_effects_db(effects_db_path: str) -> None:
    conn = sqlite3.connect(effects_db_path, timeout=30.0)
    try:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS effects (
                trial INTEGER NOT NULL,
                pid INTEGER NOT NULL,
                run_id TEXT,
                task_id TEXT NOT NULL,
                attempt INTEGER NOT NULL,
                timestamp REAL NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def _insert_effect(task: Task, effects_db_path: str, trial: int) -> None:
    conn = sqlite3.connect(effects_db_path, timeout=30.0)
    try:
        conn.execute(
            """
            INSERT INTO effects (trial, pid, run_id, task_id, attempt, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                trial,
                os.getpid(),
                task._run_id,
                task.task_id,
                task.attempt_count,
                time.time(),
            ),
        )
        conn.commit()
    finally:
        conn.close()


def _write_marker(marker_path: str) -> None:
    tmp_path = f"{marker_path}.tmp"
    Path(tmp_path).write_text(str(os.getpid()), encoding="utf-8")
    os.replace(tmp_path, marker_path)


def runner_commit_only(task: Task) -> bool:
    _insert_effect(task, task.inputs["effects_db"], int(task.inputs["trial"]))
    return True


def runner_commit_then_sleep(task: Task) -> bool:
    _insert_effect(task, task.inputs["effects_db"], int(task.inputs["trial"]))
    marker = task.inputs.get("marker_path")
    if marker:
        _write_marker(str(marker))
    time.sleep(float(task.inputs["sleep_seconds"]))
    return True


def runner_marker_then_sleep_before_insert(task: Task) -> bool:
    marker = task.inputs["marker_path"]
    _write_marker(str(marker))
    time.sleep(float(task.inputs["sleep_seconds"]))
    _insert_effect(task, task.inputs["effects_db"], int(task.inputs["trial"]))
    return True


def _is_pid_alive(pid: int) -> bool:
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return False
    try:
        exit_code = ctypes.c_ulong()
        if kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
            return exit_code.value == STILL_ACTIVE
        return False
    finally:
        kernel32.CloseHandle(handle)


def _open_watch_handle(pid: int) -> int | None:
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(
        PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE,
        False,
        pid,
    )
    return int(handle) if handle else None


def _wait_and_get_exit_code(handle: int) -> int | None:
    kernel32 = ctypes.windll.kernel32
    try:
        kernel32.WaitForSingleObject(handle, 5000)
        exit_code = ctypes.c_ulong()
        if kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
            return int(exit_code.value)
        return None
    finally:
        kernel32.CloseHandle(handle)


def _taskkill_tree(pid: int) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["taskkill", "/F", "/T", "/PID", str(pid)],
        capture_output=True,
        text=True,
        check=False,
    )


def _wait_for_marker(marker_path: Path, proc: subprocess.Popen[str], timeout_s: float = 15.0) -> int:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if marker_path.exists():
            try:
                text = marker_path.read_text(encoding="utf-8").strip()
                if text:
                    return int(text)
            except PermissionError:
                pass
        if proc.poll() is not None:
            raise RuntimeError(
                f"Engine subprocess exited early with code {proc.returncode}: "
                f"stdout={proc.stdout.read() if proc.stdout else ''} "
                f"stderr={proc.stderr.read() if proc.stderr else ''}"
            )
        time.sleep(0.02)
    raise TimeoutError(f"Timed out waiting for marker {marker_path}")


def _wait_pid_gone(pid: int, timeout_s: float = 5.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if not _is_pid_alive(pid):
            return True
        time.sleep(0.02)
    return not _is_pid_alive(pid)


def _fetch_effects(effects_db_path: str) -> list[tuple[int, int, str | None, str, int, float]]:
    conn = sqlite3.connect(effects_db_path, timeout=30.0)
    try:
        return conn.execute(
            "SELECT trial, pid, run_id, task_id, attempt, timestamp FROM effects ORDER BY rowid ASC"
        ).fetchall()
    finally:
        conn.close()


def _fetch_task_summary(engine_db_path: str, run_id: str, task_id: str) -> tuple[str, int]:
    conn = get_connection(engine_db_path)
    try:
        row = conn.execute(
            """
            SELECT new_state, attempt_count
            FROM task_events
            WHERE run_id = ? AND task_id = ?
            ORDER BY id DESC
            LIMIT 1
            """,
            (run_id, task_id),
        ).fetchone()
        if row is None:
            return ("unknown", 0)
        return (str(row[0]), int(row[1]))
    finally:
        conn.close()


def _build_workflow(
    trial: int,
    run_id: str,
    effects_db_path: str,
    timeout_seconds: float | None,
    sleep_seconds: float,
    marker_path: str | None,
) -> Workflow:
    task = Task(
        task_id="effect-task",
        workflow_id=f"wf-{run_id}",
        name="Effect Task",
        description="Insert one row into effects table",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=MAX_ATTEMPTS, delay_seconds=RETRY_DELAY_SECONDS),
        timeout_seconds=timeout_seconds,
        inputs={
            "trial": trial,
            "effects_db": effects_db_path,
            "sleep_seconds": sleep_seconds,
            "marker_path": marker_path,
        },
    )
    return Workflow(
        workflow_id=f"wf-{run_id}",
        name="Retry Duplicates Experiment",
        description="Experiment workflow",
        tasks=[task],
    )


@dataclass
class TrialResult:
    scenario: str
    trial: int
    rows: int
    final_state: str
    attempts: int
    exit_codes: list[int | None]
    pids_gone: list[bool]
    attempt_ids: list[tuple[int, int, str | None, str]]


def run_scenario_a(base_dir: Path) -> list[TrialResult]:
    results: list[TrialResult] = []
    for trial in range(1, TRIALS + 1):
        trial_dir = base_dir / f"A_trial_{trial:02d}"
        trial_dir.mkdir(parents=True, exist_ok=True)
        engine_db = str(trial_dir / "engine.db")
        effects_db = str(trial_dir / "effects.db")
        _init_effects_db(effects_db)

        run_id = f"A-{trial:02d}"
        wf = _build_workflow(trial, run_id, effects_db, 30.0, 0.0, None)
        conn = get_connection(engine_db)
        try:
            run_workflow(
                wf,
                {},
                time.time,
                runner_commit_only,
                conn,
                max_concurrency=1,
                executor="process",
                run_id=run_id,
            )
        finally:
            conn.close()

        effects = _fetch_effects(effects_db)
        final_state, attempts = _fetch_task_summary(engine_db, run_id, "effect-task")
        attempt_ids = [(r[4], r[1], r[2], r[3]) for r in effects]
        results.append(
            TrialResult(
                scenario="A",
                trial=trial,
                rows=len(effects),
                final_state=final_state,
                attempts=attempts,
                exit_codes=[],
                pids_gone=[],
                attempt_ids=attempt_ids,
            )
        )
    return results


def run_scenario_b(base_dir: Path) -> list[TrialResult]:
    results: list[TrialResult] = []
    for trial in range(1, TRIALS + 1):
        trial_dir = base_dir / f"B_trial_{trial:02d}"
        trial_dir.mkdir(parents=True, exist_ok=True)
        engine_db = str(trial_dir / "engine.db")
        effects_db = str(trial_dir / "effects.db")
        _init_effects_db(effects_db)

        watched_handles: dict[int, int] = {}
        stop_watch = threading.Event()

        def watch_workers() -> None:
            while not stop_watch.is_set():
                for row in _fetch_effects(effects_db):
                    pid = int(row[1])
                    if pid not in watched_handles:
                        handle = _open_watch_handle(pid)
                        if handle is not None:
                            watched_handles[pid] = handle
                time.sleep(0.02)

        watcher = threading.Thread(target=watch_workers, daemon=True)
        watcher.start()

        run_id = f"B-{trial:02d}"
        wf = _build_workflow(
            trial,
            run_id,
            effects_db,
            TIMEOUT_SECONDS,
            SLEEP_PAST_TIMEOUT_SECONDS,
            None,
        )
        conn = get_connection(engine_db)
        try:
            run_workflow(
                wf,
                {},
                time.time,
                runner_commit_then_sleep,
                conn,
                max_concurrency=1,
                executor="process",
                run_id=run_id,
            )
        finally:
            conn.close()
            stop_watch.set()
            watcher.join(timeout=2.0)

        effects = _fetch_effects(effects_db)
        exit_codes: list[int | None] = []
        pids_gone: list[bool] = []
        for row in effects:
            pid = int(row[1])
            handle = watched_handles.pop(pid, None)
            code = _wait_and_get_exit_code(handle) if handle is not None else None
            exit_codes.append(code)
            pids_gone.append(_wait_pid_gone(pid))

        for handle in watched_handles.values():
            ctypes.windll.kernel32.CloseHandle(handle)

        final_state, attempts = _fetch_task_summary(engine_db, run_id, "effect-task")
        attempt_ids = [(r[4], r[1], r[2], r[3]) for r in effects]
        results.append(
            TrialResult(
                scenario="B",
                trial=trial,
                rows=len(effects),
                final_state=final_state,
                attempts=attempts,
                exit_codes=exit_codes,
                pids_gone=pids_gone,
                attempt_ids=attempt_ids,
            )
        )
    return results


def _run_crash_scenario(base_dir: Path, scenario: str, mode: str) -> list[TrialResult]:
    results: list[TrialResult] = []
    script_path = str(Path(__file__).resolve())
    for trial in range(1, TRIALS + 1):
        trial_dir = base_dir / f"{scenario}_trial_{trial:02d}"
        trial_dir.mkdir(parents=True, exist_ok=True)
        engine_db = str(trial_dir / "engine.db")
        effects_db = str(trial_dir / "effects.db")
        marker_path = trial_dir / "worker.marker"
        _init_effects_db(effects_db)
        run_id = f"{scenario}-{trial:02d}"

        proc = subprocess.Popen(
            [
                sys.executable,
                script_path,
                "--child-start",
                mode,
                engine_db,
                effects_db,
                run_id,
                str(trial),
                str(marker_path),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            worker_pid = _wait_for_marker(marker_path, proc)
            kill_res = _taskkill_tree(proc.pid)
            proc.wait(timeout=5.0)
        finally:
            if proc.poll() is None:
                _taskkill_tree(proc.pid)
                proc.wait(timeout=5.0)
            if proc.stdout:
                proc.stdout.close()
            if proc.stderr:
                proc.stderr.close()

        engine_gone = _wait_pid_gone(proc.pid)
        worker_gone = _wait_pid_gone(worker_pid)
        if not engine_gone or not worker_gone:
            raise RuntimeError(
                f"Process not gone after taskkill ({kill_res.returncode}): "
                f"engine_gone={engine_gone}, worker_gone={worker_gone}"
            )

        resume_proc = subprocess.run(
            [
                sys.executable,
                script_path,
                "--child-resume",
                engine_db,
                run_id,
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        _ = resume_proc

        effects = _fetch_effects(effects_db)
        final_state, attempts = _fetch_task_summary(engine_db, run_id, "effect-task")
        attempt_ids = [(r[4], r[1], r[2], r[3]) for r in effects]
        results.append(
            TrialResult(
                scenario=scenario,
                trial=trial,
                rows=len(effects),
                final_state=final_state,
                attempts=attempts,
                exit_codes=[kill_res.returncode],
                pids_gone=[engine_gone and worker_gone],
                attempt_ids=attempt_ids,
            )
        )
    return results


def _child_start(
    mode: str,
    engine_db: str,
    effects_db: str,
    run_id: str,
    trial: int,
    marker_path: str,
) -> None:
    wf = _build_workflow(
        trial,
        run_id,
        effects_db,
        30.0,
        PRE_KILL_SLEEP_SECONDS,
        marker_path,
    )
    runner = (
        runner_commit_then_sleep
        if mode == "after_commit"
        else runner_marker_then_sleep_before_insert
    )
    conn = get_connection(engine_db)
    try:
        run_workflow(
            wf,
            {},
            time.time,
            runner,
            conn,
            max_concurrency=1,
            executor="process",
            run_id=run_id,
        )
    finally:
        conn.close()


def _child_resume(engine_db: str, run_id: str) -> None:
    conn = get_connection(engine_db)
    try:
        resume_run(
            conn,
            run_id,
            runner_commit_only,
            time.time,
            max_concurrency=1,
            executor="process",
        )
    finally:
        conn.close()


def _print_scenario_report(name: str, results: list[TrialResult]) -> None:
    print(f"=== SCENARIO {name} ===")
    for r in results:
        ids_str = "; ".join(
            f"attempt={a} pid={p} run_id={rid} task_id={tid}"
            for (a, p, rid, tid) in r.attempt_ids
        )
        print(
            f"scenario={r.scenario} trial={r.trial:02d} rows={r.rows} "
            f"final_state={r.final_state} attempts={r.attempts} "
            f"exit_codes={r.exit_codes} pids_gone={r.pids_gone} "
            f"identifiers=[{ids_str}]"
        )
    gt1 = sum(1 for r in results if r.rows > 1)
    eq0 = sum(1 for r in results if r.rows == 0)
    print(f"SUMMARY {name}: total={len(results)} gt_1_row={gt1} eq_0_rows={eq0}")


def main() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == "--child-start":
        _, _, mode, engine_db, effects_db, run_id, trial_str, marker_path = sys.argv
        _child_start(mode, engine_db, effects_db, run_id, int(trial_str), marker_path)
        return 0
    if len(sys.argv) >= 2 and sys.argv[1] == "--child-resume":
        _, _, engine_db, run_id = sys.argv
        _child_resume(engine_db, run_id)
        return 0

    with tempfile.TemporaryDirectory(prefix="retry_dup_exp_") as tmp:
        base_dir = Path(tmp)
        res_a = run_scenario_a(base_dir)
        _print_scenario_report("A", res_a)
        if any(r.rows != 1 for r in res_a):
            print("HARNESS SUSPECT: Scenario A produced unexpected row count")
            return 2

        res_b = run_scenario_b(base_dir)
        _print_scenario_report("B", res_b)

        res_c = _run_crash_scenario(base_dir, "C", "after_commit")
        _print_scenario_report("C", res_c)

        res_d = _run_crash_scenario(base_dir, "D", "before_commit")
        _print_scenario_report("D", res_d)
        if any(r.rows != 1 for r in res_d):
            print("HARNESS SUSPECT: Scenario D produced unexpected row count")
            return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
