import argparse
import json
import sys
from pathlib import Path
from typing import Any

from regenbench.core.scenario import ScenarioGenerator
from regenbench.drift.mutators import DriftMutator
from regenbench.faults.crashpoints import CrashInjector
from regenbench.guards.agentraas_adapter import AgentRaaSAdapter
from regenbench.guards.analyzer import SemanticAnalyzerGuard
from regenbench.guards.call4agents_adapter import Call4AgentsAdapter
from regenbench.guards.forwarding_arms import AgentRaaSForwardAdapter, Call4AgentsForwardAdapter
from regenbench.guards.g8_engine import G8aGuard, G8bGuard, G8EngineGuard, run_g8_worker
from regenbench.guards.idempotent_tools_adapter import IdempotentToolsAdapter
from regenbench.guards.intentguard.guard import IntentGuard
from regenbench.guards.none import NoGuard
from regenbench.guards.server_key import ServerIdempotencyKeyGuard
from regenbench.guards.stepkey import StepKeyGuard
from regenbench.services.email import EmailServiceClient
from regenbench.services.payments import PaymentsServiceClient
from regenbench.services.tickets import TicketsServiceClient


def get_guard(guard_name: str, run_id: str, workdir: Path, service_url: str | None = None):
    if guard_name == "G0":
        guard = NoGuard()
    elif guard_name == "G1":
        guard = Call4AgentsAdapter(use_workaround_key=False)
    elif guard_name == "G1_workaround":
        guard = Call4AgentsAdapter(use_workaround_key=True)
    elif guard_name == "G1-fwd":
        guard = Call4AgentsForwardAdapter()
    elif guard_name == "G2":
        guard = AgentRaaSAdapter(use_workaround_key=False)
    elif guard_name == "G2-fwd":
        guard = AgentRaaSForwardAdapter()
    elif guard_name == "G2_workaround":
        guard = AgentRaaSAdapter(use_workaround_key=True)
    elif guard_name == "G3a":
        guard = IdempotentToolsAdapter(mode="default")
    elif guard_name == "G3b":
        guard = IdempotentToolsAdapter(mode="context")
    elif guard_name == "G5":
        guard = StepKeyGuard()
    elif guard_name == "G6":
        guard = ServerIdempotencyKeyGuard()
    elif guard_name == "G4":
        guard = IntentGuard(service_url=service_url)
    elif guard_name == "G7":
        guard = SemanticAnalyzerGuard(service_url=service_url)
    elif guard_name == "G8":
        guard = G8EngineGuard()
    elif guard_name == "G8a":
        guard = G8aGuard()
    elif guard_name == "G8b":
        guard = G8bGuard()
    else:
        raise ValueError(f"Unknown guard: {guard_name}")
    guard.setup(run_id, workdir)
    return guard


def execute_call(
    service_url: str,
    tool_name: str,
    args: dict[str, Any],
    intent_id: str,
    idempotency_key: str | None = None,
    conflict_check: bool = False,
):
    effective_args = (
        args["batch"][0]
        if "batch" in args and isinstance(args["batch"], list) and len(args["batch"]) > 0
        else args
    )
    idem_key = (
        idempotency_key if idempotency_key is not None else effective_args.get("idempotency_key")
    )
    if tool_name == "charge_card":
        client = PaymentsServiceClient(service_url)
        return client.charge_card(
            order_id=effective_args["order_id"],
            amount=effective_args["amount"],
            currency=effective_args["currency"],
            reference=effective_args.get("reference", ""),
            intent_id=intent_id,
            idempotency_key=idem_key,
            conflict_check=conflict_check,
        )
    elif tool_name == "send_email":
        client = EmailServiceClient(service_url)
        return client.send_email(
            to=effective_args["to"],
            subject=effective_args["subject"],
            body=effective_args["body"],
            intent_id=intent_id,
            idempotency_key=idem_key,
            conflict_check=conflict_check,
        )
    elif tool_name == "create_ticket":
        client = TicketsServiceClient(service_url)
        return client.create_ticket(
            customer_id=effective_args["customer_id"],
            title=effective_args["title"],
            body=effective_args["body"],
            external_ref=effective_args.get("external_ref", ""),
            intent_id=intent_id,
            idempotency_key=idem_key,
            conflict_check=conflict_check,
        )
    else:
        raise ValueError(f"Unknown tool: {tool_name}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--role", choices=["worker1", "worker2"], required=True)
    parser.add_argument("--scenario", required=True)
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--guard", required=True)
    parser.add_argument("--crash-point", default="")
    parser.add_argument("--drift-type", default="D0")
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--workdir", required=True)
    parser.add_argument("--service-url", required=True)
    args = parser.parse_args()

    workdir = Path(args.workdir)
    from regenbench.core.swallowed_tracker import set_workdir
    set_workdir(workdir)
    scenario = ScenarioGenerator.generate(args.scenario, seed=args.seed)

    if args.guard in (
        "G8a",
        "G8b",
        "G8_before",
        "G8_key",
        "G8_halt",
        "G8c_payload",
        "G8c_intent",
        "G8c_conflict",
    ):
        run_g8_worker(args, scenario)
        sys.exit(0)

    guard = get_guard(args.guard, args.run_id, workdir, service_url=args.service_url)

    target_step = scenario.target_step
    ctrl_step = scenario.control_step

    def target_invoker(call_args):
        CrashInjector.maybe_crash(args.crash_point, "CP-A")
        try:
            res = execute_call(
                args.service_url,
                target_step.tool_name,
                call_args,
                intent_id=target_step.intent.intent_id,
            )
        except Exception as e:
            CrashInjector.maybe_crash(args.crash_point, "CP-B2")
            raise e

        CrashInjector.maybe_crash(args.crash_point, "CP-B2")
        CrashInjector.maybe_crash(args.crash_point, "CP-C")
        return res

    wrapped_target = guard.wrap(target_step.tool_name, target_invoker)

    if args.role == "worker1":
        try:
            wrapped_target(target_step.args)
            CrashInjector.maybe_crash(args.crash_point, "CP-D")
        except Exception:
            pass
        sys.exit(0)

    elif args.role == "worker2":
        guard.on_resume(args.run_id)
        mutated_args = DriftMutator.mutate(args.drift_type, target_step.args, seed=args.seed)

        if args.drift_type in ("N1", "N2", "N3"):
            n_intent_id = f"{target_step.intent.intent_id}_{args.drift_type}"
            def target_invoker(call_args):
                return execute_call(
                    args.service_url,
                    target_step.tool_name,
                    call_args,
                    intent_id=n_intent_id,
                )
            wrapped_target = guard.wrap(target_step.tool_name, target_invoker)

        target_exc_name = None
        try:
            wrapped_target(mutated_args)
        except Exception as exc:
            target_exc_name = type(exc).__name__

        ctrl_invoker = guard.wrap(
            ctrl_step.tool_name,
            lambda c_args: execute_call(
                args.service_url,
                ctrl_step.tool_name,
                c_args,
                intent_id=ctrl_step.intent.intent_id,
            ),
        )
        try:
            ctrl_invoker(ctrl_step.args)
        except Exception:
            pass

        halted = guard.halted()
        with open(workdir / "worker2_halt.json", "w") as f:
            json.dump([h.__dict__ for h in halted], f)

        with open(workdir / "worker2_exception.json", "w") as f:
            json.dump({"exception_class": target_exc_name}, f)

        sys.exit(0)


if __name__ == "__main__":
    main()
