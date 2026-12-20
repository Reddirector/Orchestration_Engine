from __future__ import annotations

import os
import sqlite3
import time
from pathlib import Path

import pytest
from _process_helpers import run_until_marker_and_kill

from orchestration_engine.errors import WorkflowValidationError
from orchestration_engine.models import (
    RetryPolicy,
    Task,
    TaskResult,
    TaskState,
    Workflow,
    WorkflowStatus,
)
from orchestration_engine.persistence import get_connection
from orchestration_engine.runner import resume_run, run_workflow
from orchestration_engine.subworkflows import execute_subworkflow, make_subworkflow_runner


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
    Path(marker).write_text(str(os.getpid()), encoding="utf-8")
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
    run_until_marker_and_kill(child_code, marker)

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


def test_parent_task_two_subworkflows_different_orders_and_retry(tmp_path: Path) -> None:
    engine_db = tmp_path / "engine.db"
    effects_db = tmp_path / "effects.db"
    with sqlite3.connect(effects_db) as econn:
        econn.execute(
            "CREATE TABLE effects (order_id TEXT NOT NULL, idempotency_key TEXT NOT NULL UNIQUE)"
        )
        econn.commit()

    def child_runner(child_task: Task) -> bool:
        order_id = str(child_task.inputs["order_id"])
        with sqlite3.connect(effects_db, timeout=10.0) as econn:
            try:
                econn.execute(
                    "INSERT INTO effects (order_id, idempotency_key) VALUES (?, ?)",
                    (order_id, child_task.idempotency_key),
                )
                econn.commit()
            except sqlite3.IntegrityError:
                pass
        return True

    def parent_runner(parent_task: Task) -> TaskResult:
        sub_conn = get_connection(engine_db)
        try:
            for order_id in ("order-1", "order-2"):
                sub_wf = Workflow(
                    workflow_id="order-wf",
                    name="Order WF",
                    description="d",
                    tasks=[
                        Task(
                            task_id="charge-order",
                            workflow_id="order-wf",
                            name="Charge Order",
                            description="d",
                            dependencies=[],
                            state=TaskState.PENDING,
                            retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
                            inputs={"order_id": order_id},
                        )
                    ],
                )
                res = execute_subworkflow(
                    sub_conn,
                    parent_task._run_id or "p",
                    parent_task,
                    sub_wf,
                    child_runner,
                    subworkflow_key=order_id,
                )
                if not res.ok:
                    return res
        finally:
            sub_conn.close()
        return TaskResult(ok=parent_task.attempt_count >= 2)

    parent_task = Task(
        task_id="process-orders",
        workflow_id="parent-orders-wf",
        name="Process Orders",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=2, delay_seconds=0.01),
    )
    conn = get_connection(engine_db)
    try:
        run_workflow(
            Workflow("parent-orders-wf", "Parent Orders WF", "d", [parent_task]),
            {},
            time.time,
            parent_runner,
            conn,
            run_id="parent-orders-run-1",
        )
    finally:
        conn.close()

    with sqlite3.connect(effects_db) as econn:
        rows = econn.execute(
            "SELECT order_id, idempotency_key FROM effects ORDER BY rowid ASC"
        ).fetchall()
    assert [r[0] for r in rows] == ["order-1", "order-2"]


def test_reused_child_run_id_tables_with_changed_inputs(tmp_path: Path) -> None:
    import json as json_mod

    engine_db = tmp_path / "engine.db"
    conn = get_connection(engine_db)
    observed_child_run_ids: list[str] = []

    def child_runner(child_task: Task) -> TaskResult:
        return TaskResult(ok=True, output={"amount": child_task.inputs["amount"]})

    def parent_runner(parent_task: Task) -> TaskResult:
        amount = 100
        sub_wf = Workflow(
            workflow_id="child-reuse-wf",
            name="Child Reuse WF",
            description="d",
            tasks=[
                Task(
                    task_id="child-step",
                    workflow_id="child-reuse-wf",
                    name="Child Step",
                    description="d",
                    dependencies=[],
                    state=TaskState.PENDING,
                    retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
                    inputs={"amount": amount},
                )
            ],
        )
        sub_conn = get_connection(engine_db)
        try:
            res = execute_subworkflow(
                sub_conn,
                parent_task._run_id or "p",
                parent_task,
                sub_wf,
                child_runner,
            )
            assert isinstance(res.output, dict)
            observed_child_run_ids.append(str(res.output["child_run_id"]))
        finally:
            sub_conn.close()
        return TaskResult(ok=parent_task.attempt_count >= 2)

    parent_task = Task(
        task_id="parent-reuse",
        workflow_id="parent-reuse-wf",
        name="Parent Reuse",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=2, delay_seconds=0.01),
    )
    try:
        run_workflow(
            Workflow("parent-reuse-wf", "Parent Reuse WF", "d", [parent_task]),
            {},
            time.time,
            parent_runner,
            conn,
            run_id="parent-reuse-run-1",
        )
        assert len(observed_child_run_ids) == 2
        assert observed_child_run_ids[0] == observed_child_run_ids[1]
        child_run_id = observed_child_run_ids[0]

        sub_runs = conn.execute(
            "SELECT parent_run_id, parent_task_id, child_run_id, workflow_id, status "
            "FROM subworkflow_runs WHERE child_run_id = ?",
            (child_run_id,),
        ).fetchall()
        events = conn.execute(
            "SELECT id, task_id, old_state, new_state, attempt_count "
            "FROM task_events WHERE run_id = ? ORDER BY id ASC",
            (child_run_id,),
        ).fetchall()
        run_row = conn.execute(
            "SELECT status, definition_json FROM runs WHERE run_id = ?",
            (child_run_id,),
        ).fetchone()
    finally:
        conn.close()

    assert run_row is not None
    print(f"subworkflow_runs: {sub_runs}")
    print(f"task_events: {events}")
    print(f"runs.status: {run_row[0]}")
    print(f"runs.definition_json: {run_row[1]}")

    assert len(sub_runs) == 1
    assert len(events) == 6
    parsed_def = json_mod.loads(run_row[1])
    assert parsed_def["tasks"][0]["inputs"] == {"amount": 100}


def test_two_subworkflow_calls_without_key_in_same_attempt_raises(tmp_path: Path) -> None:
    engine_db = tmp_path / "engine.db"
    conn = get_connection(engine_db)
    child_calls = 0

    def child_runner(_child_task: Task) -> bool:
        nonlocal child_calls
        child_calls += 1
        return True

    def _make_child() -> Workflow:
        return Workflow(
            workflow_id="child-dup-wf",
            name="Child Dup WF",
            description="d",
            tasks=[
                Task(
                    task_id="child-step",
                    workflow_id="child-dup-wf",
                    name="Child Step",
                    description="d",
                    dependencies=[],
                    state=TaskState.PENDING,
                    retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
                )
            ],
        )

    parent_task = Task(
        task_id="parent-dup",
        workflow_id="parent-dup-wf",
        name="Parent Dup",
        description="d",
        dependencies=[],
        state=TaskState.RUNNING,
        retry_policy=RetryPolicy(max_attempts=2, delay_seconds=0.01),
        attempt_count=1,
        _run_id="parent-dup-run-1",
    )
    try:
        execute_subworkflow(conn, "parent-dup-run-1", parent_task, _make_child(), child_runner)
        with pytest.raises(WorkflowValidationError, match="subworkflow_key"):
            execute_subworkflow(conn, "parent-dup-run-1", parent_task, _make_child(), child_runner)
        assert child_calls == 1

        # Retry of the parent (attempt_count=2) with one call still works
        parent_task.attempt_count = 2
        res = execute_subworkflow(
            conn, "parent-dup-run-1", parent_task, _make_child(), child_runner
        )
        assert res.ok is True
        assert child_calls == 2
    finally:
        conn.close()


def test_reused_child_run_id_differing_definition_or_inputs_raises(tmp_path: Path) -> None:
    engine_db = tmp_path / "engine.db"
    conn = get_connection(engine_db)
    child_calls = 0

    def child_runner(_child_task: Task) -> bool:
        nonlocal child_calls
        child_calls += 1
        return True

    def _make_child(amount: int) -> Workflow:
        return Workflow(
            workflow_id="child-mismatch-wf",
            name="Child Mismatch WF",
            description="d",
            tasks=[
                Task(
                    task_id="child-step",
                    workflow_id="child-mismatch-wf",
                    name="Child Step",
                    description="d",
                    dependencies=[],
                    state=TaskState.PENDING,
                    retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
                    inputs={"amount": amount},
                )
            ],
        )

    parent_task = Task(
        task_id="parent-mismatch",
        workflow_id="parent-mismatch-wf",
        name="Parent Mismatch",
        description="d",
        dependencies=[],
        state=TaskState.RUNNING,
        retry_policy=RetryPolicy(max_attempts=2, delay_seconds=0.01),
        attempt_count=1,
        _run_id="parent-mismatch-run-1",
    )
    try:
        res1 = execute_subworkflow(
            conn, "parent-mismatch-run-1", parent_task, _make_child(100), child_runner
        )
        assert isinstance(res1.output, dict)
        child_run_id = str(res1.output["child_run_id"])
        old_row = conn.execute(
            "SELECT definition_json FROM runs WHERE run_id = ?", (child_run_id,)
        ).fetchone()
        assert old_row is not None
        print(f"old definition_json: {old_row[0]}")

        parent_task.attempt_count = 2
        with pytest.raises(WorkflowValidationError, match="differ") as exc_info:
            execute_subworkflow(
                conn, "parent-mismatch-run-1", parent_task, _make_child(200), child_runner
            )
        print(f"new mismatch error: {exc_info.value}")
        assert child_calls == 1

        after_row = conn.execute(
            "SELECT definition_json FROM runs WHERE run_id = ?", (child_run_id,)
        ).fetchone()
        assert after_row == old_row
    finally:
        conn.close()


def test_make_subworkflow_runner_accepts_subworkflow_key(tmp_path: Path) -> None:
    engine_db = tmp_path / "engine.db"
    child_wf_1 = Workflow(
        workflow_id="wrap-wf",
        name="Wrap WF",
        description="d",
        tasks=[
            Task(
                task_id="wrap-step",
                workflow_id="wrap-wf",
                name="Wrap Step",
                description="d",
                dependencies=[],
                state=TaskState.PENDING,
                retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
                inputs={"inst": 1},
            )
        ],
    )
    child_wf_2 = Workflow(
        workflow_id="wrap-wf",
        name="Wrap WF",
        description="d",
        tasks=[
            Task(
                task_id="wrap-step",
                workflow_id="wrap-wf",
                name="Wrap Step",
                description="d",
                dependencies=[],
                state=TaskState.PENDING,
                retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
                inputs={"inst": 2},
            )
        ],
    )
    seen_keys: list[str] = []

    def child_runner(t: Task) -> bool:
        seen_keys.append(t.idempotency_key)
        return True

    r1 = make_subworkflow_runner(
        child_wf_1,
        child_runner,
        conn_factory=lambda: get_connection(engine_db),
        subworkflow_key="inst-1",
    )
    r2 = make_subworkflow_runner(
        child_wf_2,
        child_runner,
        conn_factory=lambda: get_connection(engine_db),
        subworkflow_key="inst-2",
    )

    parent_task = Task(
        task_id="wrap-parent",
        workflow_id="wrap-parent-wf",
        name="Wrap Parent",
        description="d",
        dependencies=[],
        state=TaskState.RUNNING,
        retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
        attempt_count=1,
        _run_id="wrap-parent-run-1",
    )
    res1 = r1(parent_task)
    res2 = r2(parent_task)
    assert res1.ok and res2.ok
    assert len(seen_keys) == 2
    assert seen_keys[0] != seen_keys[1]


def test_idempotency_key_for_intent_scoping_and_stability(tmp_path: Path) -> None:
    t = Task(
        task_id="pay",
        workflow_id="wf-scope",
        name="Pay",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=2, delay_seconds=0.0),
    )
    with pytest.raises(ValueError, match="run_id"):
        t.idempotency_key_for({"order_id": "o-1"})

    t._run_id = "run-scope-1"
    base_key = t.idempotency_key
    assert t.idempotency_key_for({"a": 1, "b": 2}) == t.idempotency_key_for({"b": 2, "a": 1})
    assert t.idempotency_key_for("intent-a") == t.idempotency_key_for("intent-a")
    assert t.idempotency_key_for("intent-a") != t.idempotency_key_for("intent-b")
    assert t.idempotency_key_for("intent-a") != base_key
    assert t.idempotency_key == base_key

    seen: list[tuple[str, str]] = []
    db_path = tmp_path / "scope_resume.db"
    conn = get_connection(db_path)

    def runner(task: Task) -> bool:
        seen.append((task.idempotency_key, task.idempotency_key_for({"b": 2, "a": 1})))
        return len(seen) >= 2

    wf = Workflow(
        workflow_id="wf-scope",
        name="Scope",
        description="d",
        tasks=[
            Task(
                task_id="pay",
                workflow_id="wf-scope",
                name="Pay",
                description="d",
                dependencies=[],
                state=TaskState.PENDING,
                retry_policy=RetryPolicy(max_attempts=3, delay_seconds=0.0),
            )
        ],
    )
    run_id = run_workflow(wf, {}, time.time, runner, conn)
    assert len(seen) == 2
    assert seen[0] == seen[1]

    conn.execute(
        "INSERT INTO task_events "
        "(workflow_id, task_id, old_state, new_state, timestamp, attempt_count, run_id) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        ("wf-scope", "pay", "succeeded", "running", time.time(), 2, run_id),
    )
    conn.execute("UPDATE runs SET status = 'running' WHERE run_id = ?", (run_id,))
    conn.commit()
    status = resume_run(conn, run_id, runner, time.time)
    assert status == WorkflowStatus.SUCCEEDED
    assert len(seen) == 3
    assert seen[0] == seen[2]
    conn.close()
