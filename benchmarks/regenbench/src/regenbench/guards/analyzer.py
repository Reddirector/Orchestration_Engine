import functools
import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from regenbench.guards.base import Guard, HaltInfo
from regenbench.services import TOOL_LOOKUP_MAP, lookup_service_effect


class SemanticAnalyzerGuard(Guard):
    """
    G7-rule (3-field rule, not an LLM analyzer): logs calls before execution, compares
    restored tool calls on order_id, to, or customer_id, and performs a service lookup before replay.
    """

    name: str = "G7_analyzer"
    version: str = "2.0.0"

    def __init__(self, service_url: str | None = None):
        self.run_id: str = "default_run"
        self.workdir: Path | None = None
        self.service_url: str | None = service_url
        self.prior_calls: list[dict[str, Any]] = []
        self._halted: list[HaltInfo] = []

    def set_service_url(self, service_url: str) -> None:
        self.service_url = service_url

    def setup(self, run_id: str, workdir: Path) -> None:
        self.run_id = run_id
        self.workdir = workdir
        workdir.mkdir(parents=True, exist_ok=True)
        self.prior_calls_file = workdir / "g7_prior_calls.json"
        if self.prior_calls_file.exists():
            try:
                self.prior_calls = json.loads(self.prior_calls_file.read_text())
            except Exception as exc:
                try:
                    from regenbench.core.swallowed_tracker import record_swallowed
                    record_swallowed("analyzer_setup_prior_calls", exc, self.workdir)
                except Exception:
                    pass
                self.prior_calls = []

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
            effective_dict = (
                call_dict["batch"][0]
                if "batch" in call_dict
                and isinstance(call_dict["batch"], list)
                and len(call_dict["batch"]) > 0
                else call_dict
            )

            # Check if current call matches a logged call and verify via service lookup before replay
            for prior in self.prior_calls:
                if prior.get("tool_name") == tool_name:
                    p_args = prior.get("args", {})
                    p_effective = (
                        p_args["batch"][0]
                        if "batch" in p_args
                        and isinstance(p_args["batch"], list)
                        and len(p_args["batch"]) > 0
                        else p_args
                    )
                    matched_field = None
                    matched_val = None
                    if (
                        "order_id" in effective_dict
                        and effective_dict.get("order_id") == p_effective.get("order_id")
                    ):
                        matched_field, matched_val = "order_id", p_effective.get("order_id")
                    elif (
                        "to" in effective_dict
                        and str(effective_dict.get("to", "")).lower()
                        == str(p_effective.get("to", "")).lower()
                    ):
                        matched_field, matched_val = "to", p_effective.get("to")
                    elif (
                        "customer_id" in effective_dict
                        and effective_dict.get("customer_id") == p_effective.get("customer_id")
                    ):
                        matched_field, matched_val = "customer_id", p_effective.get("customer_id")

                    if matched_field is not None and matched_val is not None:
                        if self.service_url:
                            endpoint, _ = TOOL_LOOKUP_MAP[tool_name]
                            found = lookup_service_effect(
                                self.service_url,
                                endpoint,
                                {matched_field: str(matched_val)},
                            )
                            if found is not None and found.get("found"):
                                return {
                                    "status": found.get("status", "success"),
                                    "effect_id": found.get("effect_id"),
                                    "service": found.get("service"),
                                    "action": found.get("action"),
                                    "semantic_replay": True,
                                }
                        elif prior.get("status") == "completed":
                            return prior.get("result", {"status": "deduplicated_by_analyzer"})

            # Log call entry before execution
            entry: dict[str, Any] = {
                "tool_name": tool_name,
                "args": call_dict,
                "status": "pending",
                "result": {"status": "success", "semantic_replay": True},
            }
            self.prior_calls.append(entry)
            if self.workdir:
                self.prior_calls_file.write_text(json.dumps(self.prior_calls))

            res = fn(*args, **kwargs)
            entry["status"] = "completed"
            entry["result"] = res
            if self.workdir:
                self.prior_calls_file.write_text(json.dumps(self.prior_calls))
            return res

        return wrapped

    def on_resume(self, run_id: str) -> None:
        self.run_id = run_id
        if self.workdir and self.prior_calls_file.exists():
            try:
                self.prior_calls = json.loads(self.prior_calls_file.read_text())
            except Exception as exc:
                try:
                    from regenbench.core.swallowed_tracker import record_swallowed
                    record_swallowed("analyzer_resume_prior_calls", exc, self.workdir)
                except Exception:
                    pass
                pass

    def halted(self) -> list[HaltInfo]:
        return self._halted
