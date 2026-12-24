"""Regression tests for Stage 8 bounded bug-hunt fixes."""

from __future__ import annotations

import os
import tempfile

from orchestration_engine.models import RetryPolicy, Task, TaskState, Workflow
from orchestration_engine.supervisor import WorkflowSupervisor
from orchestration_engine.validation import validate_workflow


def test_supervisor_path_mode_closes_connections() -> None:
    """WorkflowSupervisor initialized with a file path must close connections cleanly."""
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        db_path = f.name
    try:
        sup = WorkflowSupervisor(db_path)
        sup.scan_and_heal()
        sup.get_incidents()
    finally:
        # On Windows, an unclosed SQLite connection raises PermissionError ([WinError 32]).
        os.unlink(db_path)


def test_validate_workflow_deep_reversed_chain_no_recursion_error() -> None:
    """Iterative cycle check handles valid chains below MAX_TASKS_PER_WORKFLOW (5000)."""
    tasks = [
        Task(
            task_id=f"t{i}",
            workflow_id="wf_deep",
            name=f"t{i}",
            description="",
            dependencies=[f"t{i - 1}"] if i > 0 else [],
            state=TaskState.PENDING,
            retry_policy=RetryPolicy(1, 0.0),
        )
        for i in range(2000)
    ]
    tasks.reverse()
    wf = Workflow("wf_deep", "wf_deep", "", tasks)
    assert validate_workflow(wf) is True
