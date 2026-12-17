import copy
import functools
import hashlib
import json
import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import Any

from regenbench.guards.base import Guard, HaltInfo
from regenbench.guards.intentguard.normalize import normalize_declared_args
from regenbench.services import TOOL_LOOKUP_MAP, lookup_service_effect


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


class IntentGuard(Guard):
    """
    G4 IntentGuard:
    1. Intent Key: normalizes declared arguments and hashes (run_id + tool + normalized_declared_args).
    2. Reconcile-before-retry: queries downstream service lookup endpoint on INTENT/DOUBT.
    """

    name: str = "G4_intentguard"
    version: str = "2.0.0"

    def __init__(self, service_url: str | None = None):
        self.run_id: str = "default_run"
        self.workdir: Path | None = None
        self.service_url: str | None = service_url
        self._halted: list[HaltInfo] = []

    def set_service_url(self, service_url: str) -> None:
        self.service_url = service_url

    def setup(self, run_id: str, workdir: Path) -> None:
        self.run_id = run_id
        self.workdir = workdir
        workdir.mkdir(parents=True, exist_ok=True)
        self.db_path = workdir / "intentguard_store.sqlite"
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS intent_store (
                    intent_key TEXT PRIMARY KEY,
                    state TEXT NOT NULL,
                    result TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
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
            call_dict = (
                kwargs
                if kwargs
                else (args[0] if args and isinstance(args[0], dict) else {"args": args})
            )
            norm_args = normalize_declared_args(tool_name, call_dict)
            norm_str = json.dumps(norm_args, sort_keys=True)
            intent_key = hashlib.sha256(
                f"{self.run_id}:{tool_name}:{norm_str}".encode()
            ).hexdigest()

            with sqlite3.connect(str(self.db_path)) as conn:
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT state, result FROM intent_store WHERE intent_key = ?", (intent_key,)
                )
                row = cursor.fetchone()
                if row:
                    state, res_str = row[0], row[1]
                    if state == "COMMITTED" and res_str:
                        return json.loads(res_str)
                    if state in ("INTENT", "DOUBT", "COMMITTED"):
                        if not self.service_url:
                            raise RuntimeError("IntentGuard requires service_url for lookup")
                        endpoint, _ = TOOL_LOOKUP_MAP[tool_name]
                        found = lookup_service_effect(
                            self.service_url,
                            endpoint,
                            {"idempotency_key": intent_key},
                        )
                        if found is not None and found.get("found"):
                            stored = {
                                "status": found.get("status", "success"),
                                "effect_id": found.get("effect_id"),
                                "service": found.get("service"),
                                "action": found.get("action"),
                            }
                            conn.execute(
                                "UPDATE intent_store SET state = 'COMMITTED', result = ? WHERE intent_key = ?",
                                (json.dumps(stored, sort_keys=True), intent_key),
                            )
                            conn.commit()
                            return stored

                # Transition to INTENT state
                conn.execute(
                    "INSERT OR REPLACE INTO intent_store (intent_key, state, result) VALUES (?, ?, ?)",
                    (intent_key, "INTENT", None),
                )
                conn.commit()

            # Execute effect forwarding intent_key as idempotency_key
            exec_args, exec_kwargs = _with_idempotency_key(args, kwargs, intent_key)
            try:
                res = fn(*exec_args, **exec_kwargs)
            except Exception as e:
                try:
                    from regenbench.core.swallowed_tracker import record_swallowed
                    record_swallowed("intentguard_execute_fn", e, self.workdir)
                except Exception:
                    pass
                with sqlite3.connect(str(self.db_path)) as conn:
                    conn.execute(
                        "UPDATE intent_store SET state = 'DOUBT' WHERE intent_key = ?",
                        (intent_key,),
                    )
                    conn.commit()
                raise e

            # Transition to COMMITTED
            with sqlite3.connect(str(self.db_path)) as conn:
                conn.execute(
                    "UPDATE intent_store SET state = 'COMMITTED', result = ? WHERE intent_key = ?",
                    (json.dumps(res, sort_keys=True), intent_key),
                )
                conn.commit()

            return res

        return wrapped

    def on_resume(self, run_id: str) -> None:
        self.run_id = run_id

    def halted(self) -> list[HaltInfo]:
        return self._halted
