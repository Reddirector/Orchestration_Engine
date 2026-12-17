#!/usr/bin/env python3
"""Run G1-fwd and G2-fwd forwarding arms at CP-B2 on D0, D1, D2a, D2b, D3, D4, D5."""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from regenbench.core.scenario import ScenarioGenerator
from regenbench.drift.mutators import DriftMutator
from regenbench.harness.runner import TrialRunner


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    out_path = repo_root / "experiments" / "summary" / "forwarding_arms_results.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    guards = ["G1-fwd", "G2-fwd"]
    drifts = ["D0", "D1", "D2a", "D2b", "D3", "D4", "D5"]
    scenarios = ["S1", "S2", "S3"]
    seeds = list(range(10))

    tasks = [(sc, g, "CP-B2", d, s) for g in guards for d in drifts for sc in scenarios for s in seeds]
    runner = TrialRunner()

    def exec_task(item):
        sc, g, cp, d, s = item
        res = runner.run_trial(sc, g, cp, d, seed=s)
        orig_args = ScenarioGenerator.generate(sc, seed=s).target_step.args
        mut_args = DriftMutator.mutate(d, orig_args, seed=s)
        is_mut = DriftMutator.is_mutated(orig_args, mut_args)
        return {
            "run_id": f"fwd-{g}-{cp}-{d}-{sc}-{s}",
            "scenario_id": sc,
            "guard_id": g,
            "crash_point": cp,
            "drift_type": d,
            "seed": s,
            "mutated": is_mut,
            "target_outcome": res.target_outcome.value,
            "control_outcome": res.control_outcome.value if res.control_outcome else None,
            "target_commits": res.target_commits,
            "control_commits": res.control_commits,
            "halted": res.halted_for_human,
            "orig_args": orig_args,
            "mut_args": mut_args,
        }

    print(f"Running {len(tasks)} forwarding-arm trials (G1-fwd, G2-fwd at CP-B2)...")
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=16) as ex:
        rows = list(ex.map(exec_task, tasks))
    print(f"Completed {len(rows)} forwarding-arm trials in {time.time() - t0:.2f}s -> {out_path}")

    with open(out_path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
