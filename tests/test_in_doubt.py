from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

import pytest

from orchestration_engine import resolve_in_doubt
from orchestration_engine.dead_letter import DeadLetterQueue, create_dlq_hook
from orchestration_engine.errors import OrchestrationError
from orchestration_engine.models import (
    RetryPolicy,
    Task,
    TaskResult,
    TaskState,
    Workflow,
    WorkflowStatus,
)
from orchestration_engine.persistence import get_connection, get_run_history
from orchestration_engine.runner import resume_run, run_workflow
from orchestration_engine.sagas import SagaStatus, compensate_saga, run_saga


def _init_effects_db(db_path: Path) -> None:
    with sqlite3.connect(db_path, timeout=10.0) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS effects (run_id TEXT, task_id TEXT, attempt INTEGER, idempotency_key TEXT)"
        )
        conn.commit()


def _commit_then_sleep(task: Task) -> bool:
    db_path = task.inputs["effects_db"]
    with sqlite3.connect(db_path, timeout=10.0) as conn:
        conn.execute(
            "INSERT INTO effects (run_id, task_id, attempt, idempotency_key) VALUES (?, ?, ?, ?)",
            (task._run_id, task.task_id, task.attempt_count, task.idempotency_key),
        )
        conn.commit()
    marker = task.inputs.get("marker")
    if marker:
        Path(marker).write_text("committed", encoding="utf-8")
    time.sleep(float(task.inputs["sleep_seconds"]))
    return True


def _marker_then_sleep_before_commit(task: Task) -> bool:
    Path(task.inputs["marker"]).write_text("before_commit", encoding="utf-8")
    time.sleep(float(task.inputs["sleep_seconds"]))
    with sqlite3.connect(task.inputs["effects_db"], timeout=10.0) as conn:
        conn.execute(
            "INSERT INTO effects (run_id, task_id, attempt, idempotency_key) VALUES (?, ?, ?, ?)",
            (task._run_id, task.task_id, task.attempt_count, task.idempotency_key),
        )
        conn.commit()
    return True


def _commit_and_succeed(task: Task) -> bool:
    with sqlite3.connect(task.inputs["effects_db"], timeout=10.0) as conn:
        conn.execute(
            "INSERT INTO effects (run_id, task_id, attempt, idempotency_key) VALUES (?, ?, ?, ?)",
            (task._run_id, task.task_id, task.attempt_count, task.idempotency_key),
        )
        conn.commit()
    return True


def _effect_rows(db_path: Path) -> list[tuple[str, str, int, str]]:
    with sqlite3.connect(db_path, timeout=10.0) as conn:
        return conn.execute(
            "SELECT run_id, task_id, attempt, idempotency_key FROM effects ORDER BY rowid ASC"
        ).fetchall()


def test_timeout_with_halt_records_one_effect_and_in_doubt(tmp_path: Path) -> None:
    engine_db = tmp_path / "engine.db"
    effects_db = tmp_path / "effects.db"
    _init_effects_db(effects_db)

    t1 = Task(
        task_id="pay",
        workflow_id="wf-halt-timeout",
        name="Pay",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=3, delay_seconds=0.01),
        timeout_seconds=1.5,
        on_uncertain="halt",
        inputs={"effects_db": str(effects_db), "sleep_seconds": 5.0},
    )
    dep = Task(
        task_id="notify",
        workflow_id="wf-halt-timeout",
        name="Notify",
        description="d",
        dependencies=["pay"],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
        inputs={"effects_db": str(effects_db)},
    )
    conn = get_connection(engine_db)
    try:
        run_workflow(
            Workflow("wf-halt-timeout", "WF", "d", [t1, dep]),
            {},
            time.time,
            _commit_then_sleep,
            conn,
            executor="process",
            run_id="run-halt-timeout-1",
        )
    finally:
        conn.close()

    rows = _effect_rows(effects_db)
    assert len(rows) == 1
    assert t1.state == TaskState.IN_DOUBT
    assert t1.attempt_count == 1
    assert dep.state == TaskState.PENDING


def test_crash_after_commit_with_halt_moves_to_in_doubt_and_blocks_dependents(
    tmp_path: Path,
) -> None:
    engine_db = tmp_path / "engine.db"
    effects_db = tmp_path / "effects.db"
    marker = tmp_path / "committed.marker"
    _init_effects_db(effects_db)
    run_id = "run-halt-crash-after-1"

    child_code = f"""
import time
from orchestration_engine.models import RetryPolicy, Task, TaskState, Workflow
from orchestration_engine.persistence import get_connection
from orchestration_engine.runner import run_workflow
from tests.test_in_doubt import _commit_then_sleep

conn = get_connection({str(engine_db)!r})
t1 = Task(
    task_id="pay",
    workflow_id="wf-crash-after",
    name="Pay",
    description="d",
    dependencies=[],
    state=TaskState.PENDING,
    retry_policy=RetryPolicy(max_attempts=3, delay_seconds=0.01),
    timeout_seconds=30.0,
    on_uncertain="halt",
    inputs={{"effects_db": {str(effects_db)!r}, "marker": {str(marker)!r}, "sleep_seconds": 30.0}},
)
dep = Task(
    task_id="notify",
    workflow_id="wf-crash-after",
    name="Notify",
    description="d",
    dependencies=["pay"],
    state=TaskState.PENDING,
    retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
    inputs={{"effects_db": {str(effects_db)!r}}},
)
run_workflow(Workflow("wf-crash-after", "WF", "d", [t1, dep]), {{}}, time.time, _commit_then_sleep, conn, executor="process", run_id={run_id!r})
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
        status1 = resume_run(conn, run_id, _commit_and_succeed, time.time, executor="process")
        assert status1 != WorkflowStatus.SUCCEEDED
        assert len(_effect_rows(effects_db)) == 1

        # Second resume_run must preserve IN_DOUBT and on_uncertain="halt"
        status2 = resume_run(conn, run_id, _commit_and_succeed, time.time, executor="process")
        assert status2 != WorkflowStatus.SUCCEEDED
        assert len(_effect_rows(effects_db)) == 1

        history = get_run_history(conn, run_id)
        pay_states = [ev[4] for ev in history if ev[2] == "pay"]
        assert pay_states[-1] == TaskState.IN_DOUBT.value
        assert not any(ev[2] == "notify" and ev[4] == "running" for ev in history)
    finally:
        conn.close()


def test_crash_before_commit_with_halt_also_moves_to_in_doubt(tmp_path: Path) -> None:
    engine_db = tmp_path / "engine.db"
    effects_db = tmp_path / "effects.db"
    marker = tmp_path / "before.marker"
    _init_effects_db(effects_db)
    run_id = "run-halt-crash-before-1"

    child_code = f"""
import time
from orchestration_engine.models import RetryPolicy, Task, TaskState, Workflow
from orchestration_engine.persistence import get_connection
from orchestration_engine.runner import run_workflow
from tests.test_in_doubt import _marker_then_sleep_before_commit

conn = get_connection({str(engine_db)!r})
t1 = Task(
    task_id="pay",
    workflow_id="wf-crash-before",
    name="Pay",
    description="d",
    dependencies=[],
    state=TaskState.PENDING,
    retry_policy=RetryPolicy(max_attempts=3, delay_seconds=0.01),
    timeout_seconds=30.0,
    on_uncertain="halt",
    inputs={{"effects_db": {str(effects_db)!r}, "marker": {str(marker)!r}, "sleep_seconds": 30.0}},
)
run_workflow(Workflow("wf-crash-before", "WF", "d", [t1]), {{}}, time.time, _marker_then_sleep_before_commit, conn, executor="process", run_id={run_id!r})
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
        status = resume_run(conn, run_id, _commit_and_succeed, time.time, executor="process")
        assert status != WorkflowStatus.SUCCEEDED
        assert len(_effect_rows(effects_db)) == 0
        history = get_run_history(conn, run_id)
        pay_states = [ev[4] for ev in history if ev[2] == "pay"]
        assert pay_states[-1] == TaskState.IN_DOUBT.value
    finally:
        conn.close()


def test_resolve_in_doubt_mark_succeeded_and_allow_retry_with_same_key(tmp_path: Path) -> None:
    engine_db = tmp_path / "engine.db"
    effects_db = tmp_path / "effects.db"
    _init_effects_db(effects_db)

    # 1. Resolve by marking succeeded
    t1 = Task(
        task_id="pay",
        workflow_id="wf-resolve-succ",
        name="Pay",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=3, delay_seconds=0.01),
        timeout_seconds=1.5,
        on_uncertain="halt",
        inputs={"effects_db": str(effects_db), "sleep_seconds": 5.0},
    )
    dep = Task(
        task_id="notify",
        workflow_id="wf-resolve-succ",
        name="Notify",
        description="d",
        dependencies=["pay"],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
        inputs={"effects_db": str(effects_db)},
    )
    conn = get_connection(engine_db)
    try:
        run_id_1 = run_workflow(
            Workflow("wf-resolve-succ", "WF", "d", [t1, dep]),
            {},
            time.time,
            _commit_then_sleep,
            conn,
            executor="process",
            run_id="run-resolve-succ-1",
        )
        assert t1.state == TaskState.IN_DOUBT

        resolve_in_doubt(conn, run_id_1, "pay", "succeed", reason="verified effect committed")
        status_1 = resume_run(conn, run_id_1, _commit_and_succeed, time.time, executor="process")
        assert status_1 == WorkflowStatus.SUCCEEDED
        rows_1 = conn.execute(
            "SELECT task_id, old_state, new_state, error FROM task_events WHERE run_id = ?",
            (run_id_1,),
        ).fetchall()
        assert any(
            r[0] == "pay"
            and r[1] == TaskState.IN_DOUBT.value
            and r[2] == TaskState.SUCCEEDED.value
            and "verified effect committed" in (r[3] or "")
            for r in rows_1
        )

        # 2. Resolve by allowing one retry with same idempotency_key
        seen_keys: list[str] = []

        def _raise_once_then_record(task: Task) -> bool:
            seen_keys.append(task.idempotency_key)
            if task.attempt_count == 1:
                raise RuntimeError("uncertain network error")
            return True

        t2 = Task(
            task_id="pay",
            workflow_id="wf-resolve-retry",
            name="Pay",
            description="d",
            dependencies=[],
            state=TaskState.PENDING,
            retry_policy=RetryPolicy(max_attempts=3, delay_seconds=0.01),
            on_uncertain="halt",
        )
        run_id_2 = run_workflow(
            Workflow("wf-resolve-retry", "WF", "d", [t2]),
            {},
            time.time,
            _raise_once_then_record,
            conn,
            run_id="run-resolve-retry-1",
        )
        assert t2.state == TaskState.IN_DOUBT

        resolve_in_doubt(conn, run_id_2, "pay", "retry", reason="confirmed not charged")
        status_2 = resume_run(conn, run_id_2, _raise_once_then_record, time.time)
        assert status_2 == WorkflowStatus.SUCCEEDED
        assert len(seen_keys) == 2
        assert seen_keys[0] == seen_keys[1]
        rows_2 = conn.execute(
            "SELECT task_id, old_state, new_state, error FROM task_events WHERE run_id = ?",
            (run_id_2,),
        ).fetchall()
        assert any(
            r[0] == "pay"
            and r[1] == TaskState.IN_DOUBT.value
            and r[2] == TaskState.READY.value
            and "confirmed not charged" in (r[3] or "")
            for r in rows_2
        )
    finally:
        conn.close()


def test_known_failure_still_retries_and_default_retry_unchanged(tmp_path: Path) -> None:
    engine_db = tmp_path / "engine.db"
    conn = get_connection(engine_db)
    attempts_halt: list[int] = []
    attempts_default: list[int] = []

    def _return_false_first(task: Task) -> TaskResult:
        attempts_halt.append(task.attempt_count)
        return TaskResult(ok=task.attempt_count >= 2, error="explicit false")

    def _raise_first_default(task: Task) -> bool:
        attempts_default.append(task.attempt_count)
        if task.attempt_count == 1:
            raise RuntimeError("transient")
        return True

    t_halt = Task(
        task_id="known-fail",
        workflow_id="wf-known",
        name="Known Fail",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=2, delay_seconds=0.01),
        on_uncertain="halt",
    )
    t_def = Task(
        task_id="default-retry",
        workflow_id="wf-default",
        name="Default Retry",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=2, delay_seconds=0.01),
    )
    try:
        run_workflow(
            Workflow("wf-known", "WF", "d", [t_halt]),
            {},
            time.time,
            _return_false_first,
            conn,
            run_id="run-known-fail-1",
        )
        run_workflow(
            Workflow("wf-default", "WF", "d", [t_def]),
            {},
            time.time,
            _raise_first_default,
            conn,
            run_id="run-default-retry-1",
        )
    finally:
        conn.close()

    assert attempts_halt == [1, 2]
    assert t_halt.state == TaskState.SUCCEEDED
    assert attempts_default == [1, 2]
    assert t_def.state == TaskState.SUCCEEDED


def test_saga_in_doubt_does_not_compensate_until_resolved(tmp_path: Path) -> None:
    engine_db = tmp_path / "saga.db"
    conn = get_connection(engine_db)
    compensated_a = 0

    def _comp_a(_out: object) -> None:
        nonlocal compensated_a
        compensated_a += 1

    def _runner_halt(task: Task) -> TaskResult:
        if task.task_id == "stepA":
            return TaskResult(ok=True, output={"step": "A"})
        raise RuntimeError("stepB uncertain")

    # 1. Step A succeeds, step B (halt) goes IN_DOUBT -> A must NOT be compensated yet
    t_a1 = Task(
        task_id="stepA",
        workflow_id="wf-saga-1",
        name="A",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
    )
    t_b1 = Task(
        task_id="stepB",
        workflow_id="wf-saga-1",
        name="B",
        description="d",
        dependencies=["stepA"],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
        on_uncertain="halt",
    )
    try:
        res1 = run_saga(
            Workflow("wf-saga-1", "Saga 1", "d", [t_a1, t_b1]),
            _runner_halt,
            {"stepA": _comp_a},
            db_path=str(engine_db),
        )
        assert compensated_a == 0
        assert t_b1.state == TaskState.IN_DOUBT

        # Resolve B as succeeded -> no compensation
        resolve_in_doubt(conn, res1.workflow_run_id, "stepB", "succeed", reason="verified")
        status_succ = resume_run(conn, res1.workflow_run_id, _runner_halt, time.time)
        assert status_succ == WorkflowStatus.SUCCEEDED
        assert compensated_a == 0

        # 2. Repeat with resolution = failed -> compensation runs once
        t_a2 = Task(
            task_id="stepA",
            workflow_id="wf-saga-2",
            name="A",
            description="d",
            dependencies=[],
            state=TaskState.PENDING,
            retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
        )
        t_b2 = Task(
            task_id="stepB",
            workflow_id="wf-saga-2",
            name="B",
            description="d",
            dependencies=["stepA"],
            state=TaskState.PENDING,
            retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
            on_uncertain="halt",
        )
        res2 = run_saga(
            Workflow("wf-saga-2", "Saga 2", "d", [t_a2, t_b2]),
            _runner_halt,
            {"stepA": _comp_a},
            db_path=str(engine_db),
        )
        assert compensated_a == 0
        assert t_b2.state == TaskState.IN_DOUBT

        resolve_in_doubt(conn, res2.workflow_run_id, "stepB", "fail", reason="confirmed failed")
        comp_res = compensate_saga(conn, res2.workflow_run_id, {"stepA": _comp_a})
        assert comp_res.status == SagaStatus.COMPENSATED
        assert compensated_a == 1
    finally:
        conn.close()


def test_dlq_replay_in_doubt_entry_does_not_execute_task(tmp_path: Path) -> None:
    engine_db = tmp_path / "dlq_engine.db"
    dlq_db = tmp_path / "dlq.db"
    conn = get_connection(engine_db)
    dlq = DeadLetterQueue(str(dlq_db))
    hooks = create_dlq_hook(dlq, workflow_id="wf-dlq", run_id="run-dlq-1")

    def _raise_uncertain(_task: Task) -> bool:
        raise RuntimeError("uncertain crash")

    t1 = Task(
        task_id="pay",
        workflow_id="wf-dlq",
        name="Pay",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
        on_uncertain="halt",
        inputs={"amount": 50},
    )
    try:
        run_workflow(
            Workflow("wf-dlq", "WF", "d", [t1]),
            {},
            time.time,
            _raise_uncertain,
            conn,
            run_id="run-dlq-1",
            hooks=hooks,
        )
        assert t1.state == TaskState.IN_DOUBT
        msgs = dlq.list_messages(workflow_id="wf-dlq")
        assert len(msgs) == 1

        replayed = False

        def _replay_fn(**_kwargs: object) -> bool:
            nonlocal replayed
            replayed = True
            return True

        with pytest.raises(OrchestrationError, match="in_doubt"):
            dlq.replay(msgs[0].message_id, _replay_fn)
        assert replayed is False
    finally:
        conn.close()


def test_resolve_in_doubt_as_succeeded_persists_output_for_dependent(tmp_path: Path) -> None:
    engine_db = tmp_path / "resolve_out.db"
    conn = get_connection(engine_db)
    dep_received: list[dict[str, object]] = []

    def _runner(task: Task) -> TaskResult:
        if task.task_id == "step1":
            raise RuntimeError("uncertain")
        dep_received.append(dict(task.inputs))
        return TaskResult(ok=True)

    t1 = Task(
        task_id="step1",
        workflow_id="wf-out",
        name="Step 1",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
        on_uncertain="halt",
    )
    t2 = Task(
        task_id="step2",
        workflow_id="wf-out",
        name="Step 2",
        description="d",
        dependencies=["step1"],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
    )
    try:
        run_id = run_workflow(
            Workflow("wf-out", "WF", "d", [t1, t2]),
            {},
            time.time,
            _runner,
            conn,
            run_id="run-out-1",
        )
        assert t1.state == TaskState.IN_DOUBT

        resolve_in_doubt(
            conn,
            run_id,
            "step1",
            "succeed",
            reason="verified",
            output={"tx_id": "tx-999"},
        )
        status = resume_run(conn, run_id, _runner, time.time)
        assert status == WorkflowStatus.SUCCEEDED
        assert dep_received == [{"step1": {"tx_id": "tx-999"}}]
    finally:
        conn.close()


def test_resolve_in_doubt_retry_with_max_attempts_1_and_second_uncertain_failure(
    tmp_path: Path,
) -> None:
    engine_db = tmp_path / "retry_max1.db"
    conn = get_connection(engine_db)
    seen_keys: list[str] = []
    should_fail_second = True

    def _runner(task: Task) -> bool:
        seen_keys.append(task.idempotency_key)
        if len(seen_keys) == 1:
            raise RuntimeError("first uncertain")
        if should_fail_second:
            raise RuntimeError("second uncertain")
        return True

    t1 = Task(
        task_id="pay",
        workflow_id="wf-max1",
        name="Pay",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
        on_uncertain="halt",
    )
    try:
        run_id = run_workflow(
            Workflow("wf-max1", "WF", "d", [t1]),
            {},
            time.time,
            _runner,
            conn,
            run_id="run-max1-1",
        )
        assert t1.state == TaskState.IN_DOUBT

        resolve_in_doubt(conn, run_id, "pay", "retry", reason="safe to retry once")
        status_2 = resume_run(conn, run_id, _runner, time.time)
        assert status_2 != WorkflowStatus.SUCCEEDED
        assert len(seen_keys) == 2
        assert seen_keys[0] == seen_keys[1]

        ev = conn.execute(
            "SELECT new_state FROM task_events WHERE run_id = ? AND task_id = 'pay' ORDER BY id DESC LIMIT 1",
            (run_id,),
        ).fetchone()
        assert ev is not None and ev[0] == TaskState.IN_DOUBT.value
    finally:
        conn.close()


def test_resolve_in_doubt_twice_or_non_in_doubt_raises(tmp_path: Path) -> None:
    engine_db = tmp_path / "resolve_err.db"
    conn = get_connection(engine_db)

    def _runner(_task: Task) -> bool:
        raise RuntimeError("uncertain")

    t1 = Task(
        task_id="pay",
        workflow_id="wf-err",
        name="Pay",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
        on_uncertain="halt",
    )
    t_ok = Task(
        task_id="ok-task",
        workflow_id="wf-ok",
        name="OK",
        description="d",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
    )
    try:
        run_id = run_workflow(
            Workflow("wf-err", "WF", "d", [t1]),
            {},
            time.time,
            _runner,
            conn,
            run_id="run-err-1",
        )
        resolve_in_doubt(conn, run_id, "pay", "succeed", reason="first")
        with pytest.raises(OrchestrationError, match="in_doubt"):
            resolve_in_doubt(conn, run_id, "pay", "succeed", reason="second")

        run_id_ok = run_workflow(
            Workflow("wf-ok", "WF", "d", [t_ok]),
            {},
            time.time,
            lambda _t: True,
            conn,
            run_id="run-ok-1",
        )
        with pytest.raises(OrchestrationError, match="in_doubt"):
            resolve_in_doubt(conn, run_id_ok, "ok-task", "retry", reason="not in doubt")
    finally:
        conn.close()
