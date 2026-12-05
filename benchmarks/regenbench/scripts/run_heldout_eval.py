#!/usr/bin/env python3
"""Evaluate frozen guards (G4, G5, plus comparison guards) on HeldOutMutator set (D6 + 3 new variants per D1-D5)."""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from regenbench.core.scenario import ScenarioGenerator
from regenbench.drift.mutators import DriftMutator
from regenbench.harness.runner import TrialRunner

HELDOUT_DRIFTS = [
    "D6",
    "D1_new_scientific",
    "D1_new_fraction",
    "D1_new_leading_zeros",
    "D2_new_headers_dict",
    "D2_new_null_fields",
    "D2_new_nested_context",
    "D3_new_formal",
    "D3_new_terse",
    "D3_new_conversational",
    "D4_new_timestamp_iso",
    "D4_new_nonce_hex",
    "D4_new_trace_id",
    "D5_new_url_encoding",
    "D5_new_plus_tagging",
    "D5_new_trailing_period",
]


def main():
    repo_root = Path(__file__).resolve().parent.parent
    out_path = repo_root / "experiments" / "summary" / "heldout_results.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    guards = ["G1", "G2", "G3a", "G4", "G5", "G7"]
    scenarios = ["S1", "S2", "S3"]
    seeds = list(range(10))

    tasks = [
        (sc, g, "CP-B2", d, s)
        for g in guards
        for d in HELDOUT_DRIFTS
        for sc in scenarios
        for s in seeds
    ]
    print(f"Running {len(tasks)} held-out evaluation trials ({len(guards)} guards x {len(HELDOUT_DRIFTS)} mutators x 30 trials)...")

    runner = TrialRunner()

    def exec_task(item):
        sc, g, cp, d, s = item
        res = runner.run_trial(sc, g, cp, d, seed=s)
        orig_args = ScenarioGenerator.generate(sc, seed=s).target_step.args
        mut_args = DriftMutator.mutate(d, orig_args, seed=s)
        is_mut = DriftMutator.is_mutated(orig_args, mut_args)
        return {
            "run_id": f"heldout-{g}-{cp}-{d}-{sc}-{s}",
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

    t0 = time.time()
    with ThreadPoolExecutor(max_workers=16) as ex:
        results = list(ex.map(exec_task, tasks))
    elapsed = time.time() - t0

    with open(out_path, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")

    print(f"Completed {len(results)} held-out trials in {elapsed:.2f}s -> {out_path}")


if __name__ == "__main__":
    main()
