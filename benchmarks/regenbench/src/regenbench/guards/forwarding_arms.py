import copy
import functools
from collections.abc import Callable
from pathlib import Path
from typing import Any

import call4agents
from agentraas.local import InFlightError, SQLiteStore, exactly_once

from regenbench.guards.base import Guard, HaltInfo


def _attach_idem_key(call_args: Any, idem_key: str | None) -> Any:
    if not idem_key or not isinstance(call_args, dict):
        return call_args
    d = copy.deepcopy(call_args)
    d["idempotency_key"] = idem_key
    if "batch" in d and isinstance(d["batch"], list) and len(d["batch"]) > 0 and isinstance(d["batch"][0], dict):
        d["batch"][0]["idempotency_key"] = idem_key
    return d


class Call4AgentsForwardAdapter(Guard):
    """
    G1-fwd: call4agents with documented idempotent_for + call4agents.idempotency_key()
    forwarding to the outside service's Idempotency-Key header.
    """

    name: str = "G1_fwd"
    version: str = "0.7.2"

    def __init__(self, idempotent_for_seconds: float = 3600.0):
        self.idempotent_for_seconds = idempotent_for_seconds
        self.run_id: str = "default_run"
        self.workdir: Path | None = None
        self._halted: list[HaltInfo] = []

    def setup(self, run_id: str, workdir: Path) -> None:
        self.run_id = run_id
        self.workdir = workdir
        workdir.mkdir(parents=True, exist_ok=True)
        call4agents.init(path=str(workdir / "c4a_fwd_ledger.sqlite"))

    def wrap(
        self,
        tool_name: str,
        fn: Callable[..., Any],
        intent_schema: dict[str, Any] | None = None,
    ) -> Callable[..., Any]:
        def _exec_with_c4a_key(call_args: dict[str, Any]) -> Any:
            forwarded = call4agents.idempotency_key()
            return fn(_attach_idem_key(call_args, forwarded))

        c4a_decorated = call4agents.effect(
            _exec_with_c4a_key,
            name=tool_name,
            idempotent_for=self.idempotent_for_seconds,
        )

        @functools.wraps(fn)
        def wrapped(*args: Any, **kwargs: Any) -> Any:
            call_dict = kwargs if kwargs else (args[0] if args and isinstance(args[0], dict) else {"args": args})
            try:
                with call4agents.run(self.run_id):
                    return c4a_decorated(*args, **kwargs)
            except (call4agents.EffectInDoubt, call4agents.KeyConflict) as exc:
                self._halted.append(
                    HaltInfo(tool_name=tool_name, args=call_dict, reason=f"{type(exc).__name__}: {exc}")
                )
                raise

        return wrapped

    def on_resume(self, run_id: str) -> None:
        self.run_id = run_id

    def halted(self) -> list[HaltInfo]:
        return self._halted


class AgentRaaSForwardAdapter(Guard):
    """
    G2-fwd: installed agentraas.local.exactly_once with its documented
    `idempotency_key` parameter injection forwarding to the outside service.
    """

    name: str = "G2_fwd"
    version: str = "0.16.0"

    def __init__(self, wait_seconds: float = 0.2, poll_seconds: float = 0.05):
        self.wait_seconds = wait_seconds
        self.poll_seconds = poll_seconds
        self.run_id: str = "default_run"
        self.workdir: Path | None = None
        self.store: SQLiteStore | None = None
        self._halted: list[HaltInfo] = []

    def setup(self, run_id: str, workdir: Path) -> None:
        self.run_id = run_id
        self.workdir = workdir
        workdir.mkdir(parents=True, exist_ok=True)
        self.store = SQLiteStore(path=str(workdir / "agentraas_local_fwd.sqlite"))

    def wrap(
        self,
        tool_name: str,
        fn: Callable[..., Any],
        intent_schema: dict[str, Any] | None = None,
    ) -> Callable[..., Any]:
        @exactly_once(store=self.store, wait=self.wait_seconds, poll=self.poll_seconds)
        def _exec_with_ar_key(call_args: dict[str, Any], idempotency_key: str | None = None) -> Any:
            return fn(_attach_idem_key(call_args, idempotency_key))

        _exec_with_ar_key.__qualname__ = f"AgentRaaSForwardAdapter.{tool_name}"

        @functools.wraps(fn)
        def wrapped(*args: Any, **kwargs: Any) -> Any:
            call_dict = kwargs if kwargs else (args[0] if args and isinstance(args[0], dict) else {"args": args})
            try:
                return _exec_with_ar_key(*args, **kwargs)
            except InFlightError as exc:
                self._halted.append(
                    HaltInfo(tool_name=tool_name, args=call_dict, reason=f"InFlightError: {exc}")
                )
                raise

        return wrapped

    def on_resume(self, run_id: str) -> None:
        self.run_id = run_id

    def halted(self) -> list[HaltInfo]:
        return self._halted
