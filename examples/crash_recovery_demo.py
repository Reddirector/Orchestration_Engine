"""Self-contained multi-process crash-recovery demonstration.

Runs a 3-task linear DAG (extract -> transform -> load) using separate OS
worker processes (``executor="process"``), kills the coordinator process
mid-task with ``Process.kill()`` while ``transform`` is running, and recovers
via ``resume_run``. Proves via a side-effect counter file that the already
succeeded ``extract`` task is not re-executed on resume.
"""

from __future__ import annotations

import json
import multiprocessing
import os
import signal
import sqlite3
import sys
import tempfile
import time
import uuid
from pathlib import Path

from orchestration_engine import (
    Task,
    TaskResult,
    WorkflowBuilder,
    WorkflowStatus,
    get_connection,
    get_run_status,
    resume_run,
    run_workflow,
)


def _increment_counter(demo_dir: Path, task_id: str) -> int:
    counter_file = demo_dir / "counters.json"
    counts: dict[str, int] = {}
    if counter_file.exists():
        counts = json.loads(counter_file.read_text(encoding="utf-8"))
    counts[task_id] = counts.get(task_id, 0) + 1
    counter_file.write_text(json.dumps(counts, sort_keys=True), encoding="utf-8")
    return counts[task_id]


def _demo_runner(task: Task) -> TaskResult:
    demo_dir = Path(os.environ["OE_CRASH_DEMO_DIR"])
    _increment_counter(demo_dir, task.task_id)

    if task.task_id == "transform":
        marker = demo_dir / "transform_started.marker"
        if not marker.exists():
            marker.write_text(str(os.getpid()), encoding="utf-8")
            time.sleep(2.0)

    return TaskResult(ok=True, output={"task": task.task_id, "pid": os.getpid()})


def _build_demo_workflow():
    return (
        WorkflowBuilder("wf-crash-demo", "Crash Recovery Demo")
        .task("extract", "Extract data", max_attempts=2, timeout_seconds=10.0)
        .task(
            "transform",
            "Transform data",
            dependencies=["extract"],
            max_attempts=2,
            timeout_seconds=10.0,
        )
        .task("load", "Load data", dependencies=["transform"], max_attempts=2, timeout_seconds=10.0)
        .build()
    )


def _run_initial_engine(db_path: str, run_id: str) -> None:
    conn = get_connection(db_path)
    try:
        wf = _build_demo_workflow()
        run_workflow(wf, {}, time.time, _demo_runner, conn, run_id=run_id, executor="process")
    finally:
        conn.close()


def _latest_task_states(conn: sqlite3.Connection, run_id: str) -> dict[str, str]:
    rows = conn.execute(
        """
        SELECT te.task_id, te.new_state
        FROM task_events te
        INNER JOIN (
            SELECT task_id, MAX(id) AS max_id
            FROM task_events
            WHERE run_id = ?
            GROUP BY task_id
        ) latest ON te.id = latest.max_id
        """,
        (run_id,),
    ).fetchall()
    states = {row[0]: row[1] for row in rows}
    for tid in ("extract", "transform", "load"):
        states.setdefault(tid, "pending")
    return states


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        demo_dir = Path(tmp)
        os.environ["OE_CRASH_DEMO_DIR"] = str(demo_dir)
        db_path = str(demo_dir / "demo.db")
        run_id = f"demo-{uuid.uuid4().hex[:8]}"

        proc = multiprocessing.Process(target=_run_initial_engine, args=(db_path, run_id))
        proc.start()

        marker = demo_dir / "transform_started.marker"
        deadline = time.monotonic() + 15.0
        while not marker.exists():
            if not proc.is_alive() or time.monotonic() > deadline:
                print("ERROR: transform did not start before timeout", file=sys.stderr)
                if proc.is_alive():
                    proc.kill()
                proc.join()
                return 1
            time.sleep(0.05)

        worker_pid = marker.read_text(encoding="utf-8").strip()
        proc.kill()
        proc.join(timeout=5.0)
        try:
            os.kill(int(worker_pid), signal.SIGTERM)
        except OSError:
            pass

        conn = get_connection(db_path)
        try:
            before_states = _latest_task_states(conn, run_id)
            status_after = resume_run(conn, run_id, _demo_runner, time.time, executor="process")
            after_states = _latest_task_states(conn, run_id)
            run_status = get_run_status(conn, run_id)
        finally:
            conn.close()

        counts = json.loads((demo_dir / "counters.json").read_text(encoding="utf-8"))

        print(f"Run ID: {run_id}")
        print(
            f"Killed coordinator PID={proc.pid} while transform worker PID={worker_pid} was running"
        )
        print(f"Final Run Status: {status_after.value}")
        print()
        print("| Task | Before Kill | After Resume | Executions |")
        print("|---|---|---|---:|")
        for tid in ("extract", "transform", "load"):
            print(
                f"| {tid} | {before_states[tid]} | {after_states[tid]} | {counts.get(tid, 0)} |"
            )

        ok = (
            before_states["extract"] == "succeeded"
            and before_states["transform"] == "running"
            and before_states["load"] == "pending"
            and status_after == WorkflowStatus.SUCCEEDED
            and run_status == WorkflowStatus.SUCCEEDED
            and all(after_states[t] == "succeeded" for t in ("extract", "transform", "load"))
            and counts.get("extract") == 1
            and counts.get("load") == 1
        )
        return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
