from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from orchestration_engine import (
    Task,
    TaskResult,
    get_connection,
    resume_run,
    run_workflow,
)

from experiments.retry_duplicates import run_experiment as exp

TRIALS = 20


def _init_idempotent_effects_db(effects_db_path: str) -> None:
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
                timestamp REAL NOT NULL,
                idempotency_key TEXT NOT NULL UNIQUE
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS service_calls (
                trial INTEGER NOT NULL,
                attempt INTEGER NOT NULL,
                idempotency_key TEXT NOT NULL,
                status TEXT NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def _fake_idempotent_service(task: Task, effects_db_path: str, trial: int) -> dict[str, object]:
    conn = sqlite3.connect(effects_db_path, timeout=30.0)
    try:
        key = task.idempotency_key
        ts = time.time()
        try:
            conn.execute(
                """
                INSERT INTO effects (trial, pid, run_id, task_id, attempt, timestamp, idempotency_key)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (trial, os.getpid(), task._run_id, task.task_id, task.attempt_count, ts, key),
            )
            conn.execute(
                "INSERT INTO service_calls (trial, attempt, idempotency_key, status) VALUES (?, ?, ?, ?)",
                (trial, task.attempt_count, key, "accepted"),
            )
            conn.commit()
            return {"deduplicated": False, "attempt": task.attempt_count, "idempotency_key": key}
        except sqlite3.IntegrityError:
            conn.execute(
                "INSERT INTO service_calls (trial, attempt, idempotency_key, status) VALUES (?, ?, ?, ?)",
                (trial, task.attempt_count, key, "rejected"),
            )
            conn.commit()
            row = conn.execute(
                "SELECT attempt, idempotency_key FROM effects WHERE idempotency_key = ?",
                (key,),
            ).fetchone()
            assert row is not None
            return {"deduplicated": True, "attempt": int(row[0]), "idempotency_key": str(row[1])}
    finally:
        conn.close()


def runner_idempotent_commit_only(task: Task) -> TaskResult:
    out = _fake_idempotent_service(task, task.inputs["effects_db"], int(task.inputs["trial"]))
    return TaskResult(ok=True, output=out)


def runner_idempotent_commit_then_sleep(task: Task) -> TaskResult:
    out = _fake_idempotent_service(task, task.inputs["effects_db"], int(task.inputs["trial"]))
    marker = task.inputs.get("marker_path")
    if marker:
        exp._write_marker(str(marker))
    time.sleep(float(task.inputs["sleep_seconds"]))
    return TaskResult(ok=True, output=out)


def _child_start_idempotent(
    engine_db: str,
    effects_db: str,
    run_id: str,
    trial: int,
    marker_path: str,
) -> None:
    wf = exp._build_workflow(
        trial,
        run_id,
        effects_db,
        30.0,
        exp.PRE_KILL_SLEEP_SECONDS,
        marker_path,
    )
    conn = get_connection(engine_db)
    try:
        run_workflow(
            wf,
            {},
            time.time,
            runner_idempotent_commit_then_sleep,
            conn,
            max_concurrency=1,
            executor="process",
            run_id=run_id,
        )
    finally:
        conn.close()


def _child_resume_idempotent(engine_db: str, run_id: str) -> None:
    conn = get_connection(engine_db)
    try:
        resume_run(
            conn,
            run_id,
            runner_idempotent_commit_only,
            time.time,
            max_concurrency=1,
            executor="process",
        )
    finally:
        conn.close()


def _fetch_idempotent_effects(
    effects_db_path: str,
) -> list[tuple[int, int, str | None, str, int, float, str]]:
    conn = sqlite3.connect(effects_db_path, timeout=30.0)
    try:
        return conn.execute(
            "SELECT trial, pid, run_id, task_id, attempt, timestamp, idempotency_key "
            "FROM effects ORDER BY rowid ASC"
        ).fetchall()
    finally:
        conn.close()


def _fetch_service_calls(effects_db_path: str) -> list[tuple[int, str, str]]:
    conn = sqlite3.connect(effects_db_path, timeout=30.0)
    try:
        return conn.execute(
            "SELECT attempt, idempotency_key, status FROM service_calls ORDER BY rowid ASC"
        ).fetchall()
    finally:
        conn.close()


def _print_calls_report(name: str, calls_per_trial: list[tuple[int, list[tuple[int, str, str]]]]) -> None:
    print(f"=== SERVICE CALLS {name} ===")
    for trial, calls in calls_per_trial:
        accepted = sum(1 for c in calls if c[2] == "accepted")
        rejected = sum(1 for c in calls if c[2] == "rejected")
        calls_str = "; ".join(f"attempt={a} status={s} key={k[:12]}..." for a, k, s in calls)
        print(
            f"scenario={name} trial={trial:02d} total_calls={len(calls)} "
            f"accepted={accepted} rejected={rejected} calls=[{calls_str}]"
        )


def run_b_idempotent(
    base_dir: Path,
) -> tuple[list[exp.TrialResult], list[tuple[int, list[tuple[int, str, str]]]]]:
    results: list[exp.TrialResult] = []
    all_calls: list[tuple[int, list[tuple[int, str, str]]]] = []
    for trial in range(1, TRIALS + 1):
        trial_dir = base_dir / f"B_idem_trial_{trial:02d}"
        trial_dir.mkdir(parents=True, exist_ok=True)
        engine_db = str(trial_dir / "engine.db")
        effects_db = str(trial_dir / "effects.db")
        _init_idempotent_effects_db(effects_db)

        watched_handles: dict[int, int] = {}
        stop_watch = threading.Event()

        def watch_workers() -> None:
            while not stop_watch.is_set():
                for row in _fetch_idempotent_effects(effects_db):
                    pid = int(row[1])
                    if pid not in watched_handles:
                        handle = exp._open_watch_handle(pid)
                        if handle is not None:
                            watched_handles[pid] = handle
                time.sleep(0.02)

        watcher = threading.Thread(target=watch_workers, daemon=True)
        watcher.start()

        run_id = f"B-IDEM-{trial:02d}"
        wf = exp._build_workflow(
            trial,
            run_id,
            effects_db,
            exp.TIMEOUT_SECONDS,
            exp.SLEEP_PAST_TIMEOUT_SECONDS,
            None,
        )
        conn = get_connection(engine_db)
        try:
            run_workflow(
                wf,
                {},
                time.time,
                runner_idempotent_commit_then_sleep,
                conn,
                max_concurrency=1,
                executor="process",
                run_id=run_id,
            )
        finally:
            conn.close()
            stop_watch.set()
            watcher.join(timeout=2.0)

        effects = _fetch_idempotent_effects(effects_db)
        all_calls.append((trial, _fetch_service_calls(effects_db)))
        exit_codes: list[int | None] = []
        pids_gone: list[bool] = []
        for row in effects:
            pid = int(row[1])
            handle = watched_handles.pop(pid, None)
            code = exp._wait_and_get_exit_code(handle) if handle is not None else None
            exit_codes.append(code)
            pids_gone.append(exp._wait_pid_gone(pid))

        final_state, attempts = exp._fetch_task_summary(engine_db, run_id, "effect-task")
        attempt_ids = [(r[4], r[1], r[2], r[3]) for r in effects]
        results.append(
            exp.TrialResult(
                scenario="B-IDEM",
                trial=trial,
                rows=len(effects),
                final_state=final_state,
                attempts=attempts,
                exit_codes=exit_codes,
                pids_gone=pids_gone,
                attempt_ids=attempt_ids,
            )
        )
    return results, all_calls


def run_c_idempotent(
    base_dir: Path,
) -> tuple[list[exp.TrialResult], list[tuple[int, list[tuple[int, str, str]]]]]:
    results: list[exp.TrialResult] = []
    all_calls: list[tuple[int, list[tuple[int, str, str]]]] = []
    script_path = str(Path(__file__).resolve())
    for trial in range(1, TRIALS + 1):
        trial_dir = base_dir / f"C_idem_trial_{trial:02d}"
        trial_dir.mkdir(parents=True, exist_ok=True)
        engine_db = str(trial_dir / "engine.db")
        effects_db = str(trial_dir / "effects.db")
        marker_path = trial_dir / "worker.marker"
        _init_idempotent_effects_db(effects_db)
        run_id = f"C-IDEM-{trial:02d}"

        proc = subprocess.Popen(
            [
                sys.executable,
                script_path,
                "--child-start",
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
            worker_pid = exp._wait_for_marker(marker_path, proc)
            kill_res = exp._taskkill_tree(proc.pid)
            proc.wait(timeout=5.0)
        finally:
            if proc.poll() is None:
                exp._taskkill_tree(proc.pid)
                proc.wait(timeout=5.0)
            if proc.stdout:
                proc.stdout.close()
            if proc.stderr:
                proc.stderr.close()

        engine_gone = exp._wait_pid_gone(proc.pid)
        worker_gone = exp._wait_pid_gone(worker_pid)
        if not engine_gone or not worker_gone:
            raise RuntimeError("Process not gone after taskkill")

        subprocess.run(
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

        effects = _fetch_idempotent_effects(effects_db)
        all_calls.append((trial, _fetch_service_calls(effects_db)))
        final_state, attempts = exp._fetch_task_summary(engine_db, run_id, "effect-task")
        attempt_ids = [(r[4], r[1], r[2], r[3]) for r in effects]
        results.append(
            exp.TrialResult(
                scenario="C-IDEM",
                trial=trial,
                rows=len(effects),
                final_state=final_state,
                attempts=attempts,
                exit_codes=[kill_res.returncode],
                pids_gone=[engine_gone and worker_gone],
                attempt_ids=attempt_ids,
            )
        )
    return results, all_calls


def main() -> int:
    if len(sys.argv) >= 2 and sys.argv[1] == "--child-start":
        _, _, engine_db, effects_db, run_id, trial_str, marker_path = sys.argv
        _child_start_idempotent(engine_db, effects_db, run_id, int(trial_str), marker_path)
        return 0
    if len(sys.argv) >= 2 and sys.argv[1] == "--child-resume":
        _, _, engine_db, run_id = sys.argv
        _child_resume_idempotent(engine_db, run_id)
        return 0

    with tempfile.TemporaryDirectory(prefix="retry_idem_bc_") as tmp:
        base_dir = Path(tmp)
        res_b, calls_b = run_b_idempotent(base_dir)
        exp._print_scenario_report("B-IDEM", res_b)
        _print_calls_report("B-IDEM", calls_b)
        res_c, calls_c = run_c_idempotent(base_dir)
        exp._print_scenario_report("C-IDEM", res_c)
        _print_calls_report("C-IDEM", calls_c)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
