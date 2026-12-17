from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest

from orchestration_engine.models import RetryPolicy, Task, TaskResult, TaskState, Workflow, WorkflowStatus
from orchestration_engine.persistence import get_connection
from orchestration_engine.runner import resume_run, run_workflow
from orchestration_engine.subworkflows import execute_subworkflow


def _record_key_and_fail_first(task: Task) -> bool:
    db_path = task.inputs["db_path"]
    with sqlite3.connect(db_path, timeout=10.0) as conn:
        conn.execute(
            "INSERT INTO keys (run_id, task_id, attempt, idempotency_key) VALUES (?, ?, ?, ?)",
            (task._run_id, task.task_id, task.attempt_count, task.idempotency_key),
        )
    return task.attempt_count >= 2


def _record_key_and_succeed(task: Task) -> bool:
    db_path = task.inputs["db_path"]
    with sqlite3.connect(db_path, timeout=10.0) as conn:
        conn.execute(
            "INSERT INTO keys (run_id, task_id, attempt, idempotency_key) VALUES (?, ?, ?, ?)",
            (task._run_id, task.task_id, task.attempt_count, task.idempotency_key),
        )
    return True


def _record_key_then_sleep(task: Task) -> bool:
    db_path = task.inputs["db_path"]
    marker = task.inputs["marker"]
    with sqlite3.connect(db_path, timeout=10.0) as conn:
        conn.execute(
            "INSERT INTO keys (run_id, task_id, attempt, idempotency_key) VALUES (?, ?, ?, ?)",
            (task._run_id, task.task_id, task.attempt_count, task.idempotency_key),
        )
    Path(marker).write_text("running", encoding="utf-8")
    time.sleep(30.0)
    return True


def _init_keys_db(db_path: Path) -> None:
    with sqlite3.connect(db_path, timeout=10.0) as conn:
        conn.execute(
            "CREATE TABLE keys (run_id TEXT, task_id TEXT, attempt INTEGER, idempotency_key TEXT)"
        )


def test_idempotency_key_is_read_only() -> None:
    task = Task(
        task_id="t1",
        workflow_id="wf1",
        name="T1",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
        _run_id="run-1",
    )
    assert isinstance(task.idempotency_key, str) and len(task.idempotency_key) > 0
    with pytest.raises(AttributeError):
        task.idempotency_key = "override"  # type: ignore[misc]


def test_idempotency_key_identical_across_retries_in_process_worker(tmp_path: Path) -> None:
    engine_db = tmp_path / "engine.db"
    keys_db = tmp_path / "keys.db"
    _init_keys_db(keys_db)

    task = Task(
        task_id="retry-task",
        workflow_id="wf-retry",
        name="Retry Task",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=2, delay_seconds=0.01),
        inputs={"db_path": str(keys_db)},
    )
    conn = get_connection(engine_db)
    try:
        run_workflow(
            Workflow("wf-retry", "WF", "d", [task]),
            {},
            time.time,
            _record_key_and_fail_first,
            conn,
            executor="process",
            run_id="run-retry-1",
        )
    finally:
        conn.close()

    with sqlite3.connect(keys_db) as kconn:
        rows = kconn.execute(
            "SELECT attempt, idempotency_key FROM keys ORDER BY attempt ASC"
        ).fetchall()
    assert len(rows) == 2
    assert rows[0][1] == rows[1][1]


def test_idempotency_key_identical_across_resume_run_in_process_worker(tmp_path: Path) -> None:
    engine_db = tmp_path / "engine.db"
    keys_db = tmp_path / "keys.db"
    marker = tmp_path / "running.marker"
    _init_keys_db(keys_db)
    run_id = "run-resume-key-1"

    child_code = f"""
import time
from orchestration_engine.models import RetryPolicy, Task, TaskState, Workflow
from orchestration_engine.persistence import get_connection
from orchestration_engine.runner import run_workflow
from tests.test_idempotency_key import _record_key_then_sleep

conn = get_connection({str(engine_db)!r})
task = Task(
    task_id="crash-task",
    workflow_id="wf-crash",
    name="Crash Task",
    description="d",
    dependencies=[],
    state=TaskState.PENDING,
    retry_policy=RetryPolicy(max_attempts=2, delay_seconds=0.01),
    inputs={{"db_path": {str(keys_db)!r}, "marker": {str(marker)!r}}},
)
run_workflow(
    Workflow("wf-crash", "WF", "d", [task]),
    {{}},
    time.time,
    _record_key_then_sleep,
    conn,
    executor="process",
    run_id={run_id!r},
)
"""
    env = dict(os.environ)
    env["PYTHONPATH"] = "src;."
    proc = subprocess.Popen([sys.executable, "-c", child_code], env=env)
    try:
        deadline = time.perf_counter() + 10.0
        while not marker.exists():
            if proc.poll() is not None:
                raise RuntimeError(f"Child exited early: {proc.returncode}")
            if time.perf_counter() > deadline:
                raise TimeoutError("Timed out waiting for marker")
            time.sleep(0.02)
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], check=True)
        proc.wait(timeout=5.0)
    finally:
        if proc.poll() is None:
            proc.kill()

    conn = get_connection(engine_db)
    try:
        status = resume_run(
            conn,
            run_id,
            _record_key_and_succeed,
            time.time,
            executor="process",
        )
    finally:
        conn.close()

    assert status == WorkflowStatus.SUCCEEDED
    with sqlite3.connect(keys_db) as kconn:
        rows = kconn.execute(
            "SELECT attempt, idempotency_key FROM keys ORDER BY attempt ASC"
        ).fetchall()
    assert len(rows) == 2
    assert rows[0][1] == rows[1][1]


def test_idempotency_key_differs_between_runs_and_tasks(tmp_path: Path) -> None:
    engine_db = tmp_path / "engine.db"
    keys_db = tmp_path / "keys.db"
    _init_keys_db(keys_db)

    conn = get_connection(engine_db)
    try:
        for run_id in ("run-A", "run-B"):
            t1 = Task(
                task_id="task-1",
                workflow_id="wf-diff",
                name="T1",
                description="d",
                dependencies=[],
                state=TaskState.PENDING,
                retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
                inputs={"db_path": str(keys_db)},
            )
            t2 = Task(
                task_id="task-2",
                workflow_id="wf-diff",
                name="T2",
                description="d",
                dependencies=[],
                state=TaskState.PENDING,
                retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
                inputs={"db_path": str(keys_db)},
            )
            run_workflow(
                Workflow("wf-diff", "WF", "d", [t1, t2]),
                {},
                time.time,
                _record_key_and_succeed,
                conn,
                executor="process",
                run_id=run_id,
            )
    finally:
        conn.close()

    with sqlite3.connect(keys_db) as kconn:
        rows = kconn.execute("SELECT run_id, task_id, idempotency_key FROM keys").fetchall()
    assert len(rows) == 4
    keys = [r[2] for r in rows]
    assert len(set(keys)) == 4


def test_subworkflow_child_key_identical_across_parent_retries(tmp_path: Path) -> None:
    engine_db = tmp_path / "engine.db"
    conn = get_connection(engine_db)
    child_keys: list[str] = []

    def child_runner(child_task: Task) -> bool:
        print(
            f"parent_retry_test child_attempt={child_task.attempt_count} "
            f"key={child_task.idempotency_key}"
        )
        child_keys.append(child_task.idempotency_key)
        return True

    def parent_runner(parent_task: Task) -> TaskResult:
        sub_wf = Workflow(
            workflow_id="child-wf",
            name="Child WF",
            description="d",
            tasks=[
                Task(
                    task_id="child-step",
                    workflow_id="child-wf",
                    name="Child Step",
                    description="d",
                    dependencies=[],
                    state=TaskState.PENDING,
                    retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
                )
            ],
        )
        sub_conn = get_connection(engine_db)
        try:
            res = execute_subworkflow(
                sub_conn, parent_task._run_id or "p", parent_task, sub_wf, child_runner
            )
        finally:
            sub_conn.close()
        if not res.ok:
            return res
        return TaskResult(ok=parent_task.attempt_count >= 2)

    parent_task = Task(
        task_id="parent-step",
        workflow_id="parent-wf",
        name="Parent Step",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=2, delay_seconds=0.01),
    )
    try:
        status = run_workflow(
            Workflow("parent-wf", "Parent WF", "d", [parent_task]),
            {},
            time.time,
            parent_runner,
            conn,
            run_id="parent-run-retry-1",
        )
    finally:
        conn.close()

    assert status == "parent-run-retry-1"
    assert len(child_keys) == 2
    assert child_keys[0] == child_keys[1]


def test_subworkflow_child_key_identical_across_resume_run(tmp_path: Path) -> None:
    engine_db = tmp_path / "engine.db"
    conn = get_connection(engine_db)
    child_keys: list[str] = []

    def child_runner(child_task: Task) -> bool:
        print(
            f"resume_test child_attempt={child_task.attempt_count} "
            f"key={child_task.idempotency_key}"
        )
        child_keys.append(child_task.idempotency_key)
        return True

    def parent_runner_interrupt(parent_task: Task) -> TaskResult:
        sub_wf = Workflow(
            workflow_id="child-wf",
            name="Child WF",
            description="d",
            tasks=[
                Task(
                    task_id="child-step",
                    workflow_id="child-wf",
                    name="Child Step",
                    description="d",
                    dependencies=[],
                    state=TaskState.PENDING,
                    retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
                )
            ],
        )
        execute_subworkflow(conn, parent_task._run_id or "p", parent_task, sub_wf, child_runner)
        raise KeyboardInterrupt("simulated crash after child subworkflow committed")

    def parent_runner_resume(parent_task: Task) -> TaskResult:
        sub_wf = Workflow(
            workflow_id="child-wf",
            name="Child WF",
            description="d",
            tasks=[
                Task(
                    task_id="child-step",
                    workflow_id="child-wf",
                    name="Child Step",
                    description="d",
                    dependencies=[],
                    state=TaskState.PENDING,
                    retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
                )
            ],
        )
        sub_conn = get_connection(engine_db)
        try:
            return execute_subworkflow(
                sub_conn, parent_task._run_id or "p", parent_task, sub_wf, child_runner
            )
        finally:
            sub_conn.close()

    parent_task = Task(
        task_id="parent-step",
        workflow_id="parent-wf",
        name="Parent Step",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=2, delay_seconds=0.01),
    )
    run_id = "parent-run-crash-1"
    try:
        with pytest.raises(KeyboardInterrupt):
            run_workflow(
                Workflow("parent-wf", "Parent WF", "d", [parent_task]),
                {},
                time.time,
                parent_runner_interrupt,
                conn,
                executor="_inline",
                run_id=run_id,
            )
        status = resume_run(conn, run_id, parent_runner_resume, time.time)
    finally:
        conn.close()

    assert status == WorkflowStatus.SUCCEEDED
    assert len(child_keys) == 2
    assert child_keys[0] == child_keys[1]
