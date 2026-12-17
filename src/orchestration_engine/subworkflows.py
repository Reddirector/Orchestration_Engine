"""Hierarchical Sub-Workflows and Nested DAG Execution.

Enables embedding complete child workflows as single steps inside a parent workflow,
with isolated scoped inputs, error bubbling, and hierarchical run tracking.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import sqlite3
import time
from collections.abc import Callable
from typing import Any

from orchestration_engine.errors import WorkflowValidationError
from orchestration_engine.models import (
    Task,
    TaskResult,
    Workflow,
    WorkflowStatus,
)
from orchestration_engine.persistence import get_connection
from orchestration_engine.runner import _serialize_workflow, run_workflow


@dataclasses.dataclass(frozen=True)
class SubWorkflowResult:
    """Result of an embedded child workflow execution."""

    child_run_id: str
    status: WorkflowStatus
    outputs: dict[str, Any]
    error: str | None = None


def _init_subworkflow_tables(conn: sqlite3.Connection) -> None:
    with conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS subworkflow_runs (
                parent_run_id TEXT NOT NULL,
                parent_task_id TEXT NOT NULL,
                child_run_id TEXT NOT NULL PRIMARY KEY,
                workflow_id TEXT NOT NULL,
                status TEXT NOT NULL,
                created_at REAL NOT NULL,
                parent_attempt INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        cols = {
            row[1] for row in conn.execute("PRAGMA table_info(subworkflow_runs)").fetchall()
        }
        if "parent_attempt" not in cols:
            conn.execute(
                "ALTER TABLE subworkflow_runs ADD COLUMN parent_attempt INTEGER NOT NULL DEFAULT 0"
            )
        conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_subworkflow_parent
            ON subworkflow_runs (parent_run_id, parent_task_id)
            """
        )


def execute_subworkflow(
    conn: sqlite3.Connection,
    parent_run_id: str,
    parent_task: Task,
    subworkflow: Workflow,
    task_runner: Callable[[Task], bool | TaskResult],
    *,
    time_source: Callable[[], float] = time.time,
    max_concurrency: int = 1,
    subworkflow_key: str | None = None,
) -> TaskResult:
    """Execute a child workflow synchronously on behalf of a parent task.

    Records the parent-child linkage in SQLite, injects parent task inputs
    into child entry tasks, and aggregates child outputs into a TaskResult.
    """
    _init_subworkflow_tables(conn)

    # Propagate parent inputs to root tasks of the subworkflow
    if parent_task.inputs:
        for t in subworkflow.tasks:
            if not t.dependencies:
                # Merge parent inputs into root tasks
                t.inputs.update(parent_task.inputs)

    # Derive deterministic child_run_id from parent task's idempotency_key so retries/resume match
    if parent_task._run_id is None:
        parent_task._run_id = parent_run_id
    parent_key = parent_task.idempotency_key
    if subworkflow_key is None:
        derived_child_run_id = f"sub-{parent_key}"
    else:
        digest = hashlib.sha256(
            f"{len(parent_key)}:{parent_key}:{subworkflow_key}".encode("utf-8")
        ).hexdigest()
        derived_child_run_id = f"sub-{digest}"

    existing_sub = conn.execute(
        "SELECT parent_attempt FROM subworkflow_runs WHERE child_run_id = ?",
        (derived_child_run_id,),
    ).fetchone()
    if existing_sub is not None and int(existing_sub[0]) == parent_task.attempt_count:
        raise WorkflowValidationError(
            f"execute_subworkflow called multiple times for parent task {parent_task.task_id!r} "
            f"(attempt {parent_task.attempt_count}) without distinct subworkflow_key"
        )

    try:
        existing_run = conn.execute(
            "SELECT definition_json FROM runs WHERE run_id = ?",
            (derived_child_run_id,),
        ).fetchone()
    except sqlite3.OperationalError:
        existing_run = None
    if existing_run is not None:
        new_def_json = _serialize_workflow(subworkflow)
        if json.loads(existing_run[0]) != json.loads(new_def_json):
            raise WorkflowValidationError(
                f"reused child run_id {derived_child_run_id!r} has differing workflow definition "
                f"or inputs: stored={existing_run[0]} new={new_def_json}"
            )

    # Run the child workflow
    child_run_id = run_workflow(
        workflow=subworkflow,
        task_states={t.task_id: t.state for t in subworkflow.tasks},
        time_source=time_source,
        task_runner=task_runner,
        conn=conn,
        run_id=derived_child_run_id,
        max_concurrency=max_concurrency,
    )

    from orchestration_engine.status import get_run_status

    status = get_run_status(conn, child_run_id)

    # Record parent-child linkage
    with conn:
        conn.execute(
            """
            INSERT INTO subworkflow_runs (
                parent_run_id,
                parent_task_id,
                child_run_id,
                workflow_id,
                status,
                created_at,
                parent_attempt
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(child_run_id) DO UPDATE SET
                parent_run_id = excluded.parent_run_id,
                parent_task_id = excluded.parent_task_id,
                workflow_id = excluded.workflow_id,
                status = excluded.status,
                created_at = excluded.created_at,
                parent_attempt = excluded.parent_attempt
            """,
            (
                parent_run_id,
                parent_task.task_id,
                child_run_id,
                subworkflow.workflow_id,
                status.value,
                time_source(),
                parent_task.attempt_count,
            ),
        )

    # Collect outputs of all child tasks
    child_outputs: dict[str, Any] = {}
    cursor = conn.execute(
        "SELECT task_id, output_json, error FROM task_outputs WHERE run_id = ?",
        (child_run_id,),
    )

    errors: list[str] = []
    for tid, out_json, err in cursor.fetchall():
        if out_json:
            try:
                child_outputs[tid] = json.loads(out_json)
            except Exception:
                child_outputs[tid] = out_json
        if err:
            errors.append(f"Task '{tid}': {err}")

    if status == WorkflowStatus.SUCCEEDED:
        return TaskResult(
            ok=True,
            output={
                "child_run_id": child_run_id,
                "status": status.value,
                "outputs": child_outputs,
            },
        )
    return TaskResult(
        ok=False,
        output={"child_run_id": child_run_id, "status": status.value},
        error=f"Sub-workflow '{subworkflow.workflow_id}' failed ({'; '.join(errors)})",
    )


def make_subworkflow_runner(
    subworkflow: Workflow,
    child_task_runner: Callable[[Task], bool | TaskResult],
    *,
    conn_factory: Callable[[], sqlite3.Connection] | None = None,
    max_concurrency: int = 1,
    subworkflow_key: str | None = None,
) -> Callable[[Task], TaskResult]:
    """Create a Task runner function that delegates execution to a child workflow."""

    def runner(task: Task) -> TaskResult:
        # Resolve connection
        conn = conn_factory() if conn_factory else get_connection()
        parent_run = getattr(task, "_run_id", getattr(task, "run_id", "adhoc_parent_run"))
        return execute_subworkflow(
            conn=conn,
            parent_run_id=parent_run,
            parent_task=task,
            subworkflow=subworkflow,
            task_runner=child_task_runner,
            max_concurrency=max_concurrency,
            subworkflow_key=subworkflow_key,
        )

    return runner


def get_subworkflow_tree(conn: sqlite3.Connection, root_run_id: str) -> dict[str, Any]:
    """Inspect and return the full hierarchy of nested sub-workflow runs."""
    _init_subworkflow_tables(conn)

    cursor = conn.execute(
        """
        SELECT parent_task_id, child_run_id, workflow_id, status, created_at
        FROM subworkflow_runs
        WHERE parent_run_id = ?
        ORDER BY created_at ASC
        """,
        (root_run_id,),
    )
    children = []
    for task_id, child_run, wf_id, st, created in cursor.fetchall():
        nested_tree = get_subworkflow_tree(conn, child_run)
        children.append(
            {
                "parent_task_id": task_id,
                "child_run_id": child_run,
                "workflow_id": wf_id,
                "status": st,
                "created_at": created,
                "children": nested_tree.get("children", []),
            }
        )

    return {"run_id": root_run_id, "children": children}
