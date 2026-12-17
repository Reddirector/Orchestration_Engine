import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

from orchestration_engine.errors import WorkflowValidationError
from orchestration_engine.models import RetryPolicy, Task, TaskState, Workflow, WorkflowStatus
from orchestration_engine.persistence import get_connection, get_run_history
from orchestration_engine.runner import resume_run, run_workflow


@pytest.mark.skipif(not hasattr(signal, "SIGKILL"), reason="SIGKILL required for crash test")
def test_subprocess_sigkill_crash_and_resume(tmp_path: Path) -> None:
    db_file = tmp_path / "crash_test.db"
    marker_a = tmp_path / "marker_a.done"
    marker_b = tmp_path / "marker_b.started"
    marker_a_rerun = tmp_path / "marker_a.rerun"
    marker_b_done = tmp_path / "marker_b.resumed"
    run_id = "test-sigkill-run-1"

    wf_def = {
        "workflow_id": "wf-crash",
        "name": "Crash Workflow",
        "description": "Testing SIGKILL and resume",
        "tasks": [
            {
                "task_id": "stepA",
                "name": "Step A",
                "description": "First task",
                "dependencies": [],
                "retry_policy": {"max_attempts": 1, "delay_seconds": 0.1},
            },
            {
                "task_id": "stepB",
                "name": "Step B",
                "description": "Second task",
                "dependencies": ["stepA"],
                "retry_policy": {"max_attempts": 2, "delay_seconds": 0.1},
            },
        ],
    }

    child_code = f"""
import sys, time
from pathlib import Path
from orchestration_engine.persistence import get_connection
from orchestration_engine.loader import load_workflow_from_json
from orchestration_engine.runner import run_workflow

conn = get_connection({str(db_file)!r})
wf = load_workflow_from_json({json.dumps(wf_def)})

def runner(task):
    if task.task_id == "stepA":
        Path({str(marker_a)!r}).write_text("done")
        return True
    elif task.task_id == "stepB":
        Path({str(marker_b)!r}).write_text("started")
        time.sleep(30.0)
        return True
    return False

run_workflow(wf, {{}}, time.time, runner, conn, run_id={run_id!r})
"""

    env = dict(os.environ)
    env["PYTHONPATH"] = "src"

    proc = subprocess.Popen(
        [sys.executable, "-c", child_code],
        env=env,
    )

    try:
        # Wait for stepB to write its marker indicating it is RUNNING
        start_wait = time.perf_counter()
        while not marker_b.exists():
            time.sleep(0.05)
            if time.perf_counter() - start_wait > 10.0:
                raise TimeoutError("Child did not start stepB in time")

        # Now SIGKILL the child process while stepB is RUNNING
        os.kill(proc.pid, signal.SIGKILL)
        proc.wait()
    finally:
        if proc.poll() is None:
            proc.kill()

    # Verify stepA completed and stepB was running before kill
    assert marker_a.exists()
    assert marker_b.exists()

    # Now in the parent process, resume the run using resume_run
    conn = get_connection(db_file)
    try:
        def resume_runner(task: Task) -> bool:
            if task.task_id == "stepA":
                marker_a_rerun.write_text("stepA ran again!")
                return True
            elif task.task_id == "stepB":
                marker_b_done.write_text("resumed and finished")
                return True
            return True

        status = resume_run(conn, run_id, resume_runner, time.time)
        assert status == WorkflowStatus.SUCCEEDED

        # Assert completed tasks were NOT re-run
        assert not marker_a_rerun.exists(), "Completed task stepA was re-run!"

        # Assert interrupted task was retried and completed
        assert marker_b_done.exists()

        # Check run history in SQLite
        history = get_run_history(conn, run_id)
        b_events = [ev for ev in history if ev[2] == "stepB"]
        # stepB should have: READY -> RUNNING (attempt 1) -> RETRY_WAIT (interrupted)
        # -> READY -> RUNNING (attempt 2) -> SUCCEEDED (attempt 2)
        states = [ev[4] for ev in b_events]
        assert "running" in states
        assert "retry_wait" in states
        assert states[-1] == "succeeded"
        assert b_events[-1][6] == 2  # attempt_count 2
    finally:
        conn.close()


def test_resume_preserves_task_inputs(tmp_path: Path) -> None:
    db_file = tmp_path / "resume_inputs.db"
    marker = tmp_path / "running.marker"
    run_id = "test-resume-inputs-1"

    child_code = f"""
import time
from pathlib import Path
from orchestration_engine.models import RetryPolicy, Task, TaskState, Workflow
from orchestration_engine.persistence import get_connection
from orchestration_engine.runner import run_workflow

conn = get_connection({str(db_file)!r})
task = Task(
    task_id="step1",
    workflow_id="wf-inputs",
    name="Step 1",
    description="Task with inputs",
    dependencies=[],
    state=TaskState.PENDING,
    retry_policy=RetryPolicy(max_attempts=2, delay_seconds=0.01),
    inputs={{"env": "prod", "count": 42, "nested": {{"flag": True}}}},
)
wf = Workflow(workflow_id="wf-inputs", name="Inputs WF", description="test", tasks=[task])

def runner(t: Task) -> bool:
    Path({str(marker)!r}).write_text("running")
    time.sleep(30.0)
    return True

run_workflow(wf, {{}}, time.time, runner, conn, run_id={run_id!r})
"""
    env = dict(os.environ)
    env["PYTHONPATH"] = "src"
    proc = subprocess.Popen([sys.executable, "-c", child_code], env=env)
    try:
        deadline = time.perf_counter() + 10.0
        while not marker.exists():
            if proc.poll() is not None:
                raise RuntimeError(f"Child exited early: {proc.returncode}")
            if time.perf_counter() > deadline:
                raise TimeoutError("Child did not start task in time")
            time.sleep(0.02)
        proc.kill()
        proc.wait()
    finally:
        if proc.poll() is None:
            proc.kill()

    seen_inputs: list[dict[str, object]] = []

    def resume_runner(t: Task) -> bool:
        seen_inputs.append(dict(t.inputs))
        return True

    conn = get_connection(db_file)
    try:
        status = resume_run(conn, run_id, resume_runner, time.time)
    finally:
        conn.close()

    assert status == WorkflowStatus.SUCCEEDED
    assert seen_inputs == [{"env": "prod", "count": 42, "nested": {"flag": True}}]


def test_non_json_serializable_inputs_fails_at_run_start(tmp_path: Path) -> None:
    db_file = tmp_path / "bad_inputs.db"
    conn = get_connection(db_file)
    called = False

    def runner(_task: Task) -> bool:
        nonlocal called
        called = True
        return True

    task = Task(
        task_id="bad-inputs-task",
        workflow_id="wf-bad-inputs",
        name="Bad Inputs",
        description="Task with non-JSON-serializable inputs",
        dependencies=[],
        state=TaskState.PENDING,
        retry_policy=RetryPolicy(max_attempts=1, delay_seconds=0.0),
        inputs={"callback": lambda x: x},
    )
    wf = Workflow(
        workflow_id="wf-bad-inputs",
        name="Bad Inputs WF",
        description="test",
        tasks=[task],
    )
    try:
        with pytest.raises(WorkflowValidationError, match="bad-inputs-task"):
            run_workflow(wf, {}, time.time, runner, conn, run_id="bad-inputs-run")
        assert not called
    finally:
        conn.close()


def test_resume_run_without_inputs_key_in_definition_json(tmp_path: Path) -> None:
    db_file = tmp_path / "legacy_run.db"
    conn = get_connection(db_file)
    legacy_def = json.dumps(
        {
            "workflow_id": "wf-legacy",
            "name": "Legacy WF",
            "description": "No inputs key",
            "default_timeout_seconds": None,
            "tasks": [
                {
                    "task_id": "legacy-step",
                    "name": "Legacy Step",
                    "description": "Saved before inputs fix",
                    "dependencies": [],
                    "retry_policy": {"max_attempts": 2, "delay_seconds": 0.01},
                    "timeout_seconds": 30.0,
                }
            ],
        }
    )
    run_id = "legacy-run-1"
    try:
        conn.execute(
            "INSERT INTO runs "
            "(run_id, workflow_id, started_at, finished_at, status, definition_json) "
            "VALUES (?, ?, ?, NULL, 'running', ?)",
            (run_id, "wf-legacy", time.time(), legacy_def),
        )
        conn.execute(
            "INSERT INTO task_events "
            "(run_id, workflow_id, task_id, old_state, new_state, "
            "timestamp, attempt_count, next_retry_at, error) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, NULL, NULL)",
            (run_id, "wf-legacy", "legacy-step", "ready", "running", time.time(), 1),
        )
        conn.commit()

        seen_inputs: list[dict[str, object]] = []

        def runner(t: Task) -> bool:
            seen_inputs.append(dict(t.inputs))
            return True

        status = resume_run(conn, run_id, runner, time.time)
        assert status == WorkflowStatus.SUCCEEDED
        assert seen_inputs == [{}]
    finally:
        conn.close()
