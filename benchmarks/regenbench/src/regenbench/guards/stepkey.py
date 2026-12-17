import copy
import functools
import json
import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import Any

from regenbench.guards.base import Guard, HaltInfo


def _with_idempotency_key(
    args: tuple[Any, ...], kwargs: dict[str, Any], idem_key: str
) -> tuple[tuple[Any, ...], dict[str, Any]]:
    if kwargs:
        new_kwargs = dict(kwargs)
        new_kwargs["idempotency_key"] = idem_key
        return args, new_kwargs
    if args and isinstance(args[0], dict):
        d = copy.deepcopy(args[0])
        d["idempotency_key"] = idem_key
        if "batch" in d and isinstance(d["batch"], list) and len(d["batch"]) > 0 and isinstance(d["batch"][0], dict):
            d["batch"][0]["idempotency_key"] = idem_key
        return (d, *args[1:]), kwargs
    return args, kwargs


class StepKeyGuard(Guard):
    """
    G5 StepKey: Keys solely by run_id + deterministic step index / tool name.
    Forwards step_key to the server as Idempotency-Key and re-executes unfinished steps.
    """

    name: str = "G5_stepkey"
    version: str = "2.0.0"

    def __init__(self):
        self.run_id: str = "default_run"
        self.workdir: Path | None = None
        self._halted: list[HaltInfo] = []
        self._step_counter: int = 0

    def setup(self, run_id: str, workdir: Path) -> None:
        self.run_id = run_id
        self.workdir = workdir
        workdir.mkdir(parents=True, exist_ok=True)
        self._step_counter = 0
        self.db_path = workdir / "stepkey_store.sqlite"
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS step_effects (
                    step_key TEXT PRIMARY KEY,
                    status TEXT,
                    result TEXT
                )
                """
            )
            conn.commit()

    def wrap(
        self,
        tool_name: str,
        fn: Callable[..., Any],
        intent_schema: dict[str, Any] | None = None,
    ) -> Callable[..., Any]:
        @functools.wraps(fn)
        def wrapped(*args: Any, **kwargs: Any) -> Any:
            step_idx = self._step_counter
            self._step_counter += 1
            step_key = f"{self.run_id}:{step_idx}:{tool_name}"
            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT status, result FROM step_effects WHERE step_key = ?", (step_key,)
                )
                row = cursor.fetchone()
                if row and row[0] == "completed" and row[1]:
                    return json.loads(row[1])

                conn.execute(
                    "INSERT OR REPLACE INTO step_effects (step_key, status, result) VALUES (?, ?, ?)",
                    (step_key, "claimed", None),
                )
                conn.commit()

            exec_args, exec_kwargs = _with_idempotency_key(args, kwargs, step_key)
            res = fn(*exec_args, **exec_kwargs)

            with sqlite3.connect(str(self.db_path)) as conn:
                conn.execute(
                    "UPDATE step_effects SET status = 'completed', result = ? WHERE step_key = ?",
                    (json.dumps(res, sort_keys=True), step_key),
                )
                conn.commit()

            return res

        return wrapped

    def on_resume(self, run_id: str) -> None:
        self.run_id = run_id
        self._step_counter = 0

    def halted(self) -> list[HaltInfo]:
        return self._halted
