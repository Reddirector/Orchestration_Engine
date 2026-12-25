"""Regression tests for DLQ replay loophole and SQLite connection leaks."""

from __future__ import annotations

import os
import sqlite3
import tempfile
from pathlib import Path
from typing import Any

import pytest

from orchestration_engine.circuit_breaker import CircuitBreaker
from orchestration_engine.dead_letter import DeadLetterQueue
from orchestration_engine.lease import acquire_lease, get_lease, release_lease, renew_lease


def _track_connections(
    monkeypatch: pytest.MonkeyPatch, target_mod: Any
) -> tuple[list[int], list[int]]:
    """Wrap target_mod.get_connection to count opened vs explicitly closed connections."""
    opened: list[int] = []
    closed: list[int] = []
    orig_get_conn = target_mod.get_connection

    class _TrackedConn:
        def __init__(self, inner: sqlite3.Connection) -> None:
            self._inner = inner
            opened.append(id(inner))

        def close(self) -> None:
            closed.append(id(self._inner))
            self._inner.close()

        def __enter__(self) -> sqlite3.Connection:
            return self._inner.__enter__()

        def __exit__(self, *args: Any) -> Any:
            return self._inner.__exit__(*args)

        def __getattr__(self, name: str) -> Any:
            return getattr(self._inner, name)

    def _wrapped(*args: Any, **kwargs: Any) -> Any:
        return _TrackedConn(orig_get_conn(*args, **kwargs))

    monkeypatch.setattr(target_mod, "get_connection", _wrapped)
    return opened, closed


def test_dlq_replay_does_not_double_execute_on_internal_type_error() -> None:
    """Internal TypeError inside runner_func must propagate instead of calling runner again."""
    with tempfile.TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "dlq.db")
        dlq = DeadLetterQueue(db_path)
        msg_id = dlq.enqueue(
            workflow_id="wf",
            run_id="r1",
            task_id="t1",
            inputs={"x": 1},
            error="boom",
        )
        calls = 0

        def buggy_runner(x: int) -> None:
            nonlocal calls
            calls += 1
            raise TypeError(f"internal bug for {x}")

        with pytest.raises(TypeError, match="internal bug for 1"):
            dlq.replay(msg_id, buggy_runner)

        assert calls == 1


def test_dlq_replay_still_supports_single_dict_runner() -> None:
    """Signature-mismatch fallback for runner_func(inputs_dict) must keep working."""
    with tempfile.TemporaryDirectory() as tmp:
        db_path = str(Path(tmp) / "dlq.db")
        dlq = DeadLetterQueue(db_path)
        msg_id = dlq.enqueue(
            workflow_id="wf",
            run_id="r1",
            task_id="t1",
            inputs={"x": 42},
            error="boom",
        )
        seen: list[dict[str, Any]] = []

        def dict_runner(payload: dict[str, Any]) -> int:
            seen.append(payload)
            return int(payload["x"]) + 1

        assert dlq.replay(msg_id, dict_runner) == 43
        assert seen == [{"x": 42}]


def test_dlq_closes_connections(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every DeadLetterQueue operation must close the SQLite connection it opened."""
    import orchestration_engine.dead_letter as dlq_mod

    opened, closed = _track_connections(monkeypatch, dlq_mod)
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        dlq = DeadLetterQueue(db_path)
        mid = dlq.enqueue(workflow_id="wf", run_id="r1", task_id="t1", error="e")
        assert dlq.get_message(mid) is not None
        assert len(dlq.list_messages()) == 1
        assert dlq.purge(workflow_id="wf") == 1
    finally:
        if os.path.exists(db_path):
            try:
                os.unlink(db_path)
            except PermissionError:
                pass
    assert len(opened) > 0
    assert len(opened) == len(closed)


def test_lease_closes_connections(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every advisory-lease operation must close the SQLite connection it opened."""
    import orchestration_engine.lease as lease_mod

    opened, closed = _track_connections(monkeypatch, lease_mod)
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        assert acquire_lease(db_path, "res", "w1", ttl_seconds=10.0) is True
        assert renew_lease(db_path, "res", "w1", ttl_seconds=10.0) is True
        assert get_lease(db_path, "res") is not None
        assert release_lease(db_path, "res", "w1") is True
    finally:
        if os.path.exists(db_path):
            try:
                os.unlink(db_path)
            except PermissionError:
                pass
    assert len(opened) > 0
    assert len(opened) == len(closed)


def test_circuit_breaker_closes_connections(monkeypatch: pytest.MonkeyPatch) -> None:
    """Every CircuitBreaker DB operation must close the SQLite connection it opened."""
    import orchestration_engine.circuit_breaker as cb_mod

    opened, closed = _track_connections(monkeypatch, cb_mod)
    fd, db_path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    try:
        cb = CircuitBreaker("svc", db_path=db_path)
        cb.record_failure()
        cb.record_success()
    finally:
        if os.path.exists(db_path):
            try:
                os.unlink(db_path)
            except PermissionError:
                pass
    assert len(opened) > 0
    assert len(opened) == len(closed)
