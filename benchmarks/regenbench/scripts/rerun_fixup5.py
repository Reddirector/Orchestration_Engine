#!/usr/bin/env python3
"""Re-run Fix-up #5 matrix (G4..G7 full matrix + G1..G3a D1) and held-out sweep (all 6 guards) cleanly."""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

from regenbench.core.env import EnvironmentRecord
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


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    cfg_path = repo_root / "experiments" / "configs" / "reproducible_eval.yaml"
    summary_dir = repo_root / "experiments" / "summary"

    with open(cfg_path, encoding="utf-8") as f:
        m_cfg = yaml.safe_load(f)["eval_matrix"]

    scenarios = m_cfg["scenarios"]
    seeds = list(range(m_cfg["seeds"]))
    crash_points = m_cfg["crash_points"]
    core_drifts = m_cfg["core_drifts"]
    cp_b2_all = m_cfg["cp_b2_drifts"] + m_cfg["cp_b2_controls"]

    tasks = []
    # 1. G4, G5, G6, G7 full matrix
    for g in ("G4", "G5", "G6", "G7"):
        for cp in crash_points:
            for d in core_drifts:
                for sc in scenarios:
                    for s in seeds:
                        tasks.append((sc, g, cp, d, s))
        for d in cp_b2_all:
            for sc in scenarios:
                for s in seeds:
                    tasks.append((sc, g, "CP-B2", d, s))

    # 2. G1, G2, G3a D1 across all crash points (Item 6 verification)
    for g in ("G1", "G2", "G3a"):
        for cp in crash_points:
            for sc in scenarios:
                for s in seeds:
                    tasks.append((sc, g, cp, "D1", s))

    runner = TrialRunner()
    env_dict = EnvironmentRecord.capture().to_dict()

    def exec_task(item):
        sc, g, cp, d, s = item
        res = runner.run_trial(sc, g, cp, d, seed=s)
        orig_args = ScenarioGenerator.generate(sc, seed=s).target_step.args
        mut_args = DriftMutator.mutate(d, orig_args, seed=s)
        is_mut = DriftMutator.is_mutated(orig_args, mut_args)
        return {
            "run_id": f"eval-{g}-{cp}-{d}-{sc}-{s}",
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
            "requests_w1": res.requests_w1,
            "requests_w2": res.requests_w2,
            "task_runner_invocations_w2": res.task_runner_invocations_w2,
            "halted": res.halted_for_human,
            "orig_args": orig_args,
            "mut_args": mut_args,
            "env": env_dict,
        }

    print(f"Running {len(tasks)} matrix trials (G4-G7 full + G1-G3a D1)...")
    t0 = time.time()
    with ThreadPoolExecutor(max_workers=16) as ex:
        new_rows = list(ex.map(exec_task, tasks))
    print(f"Matrix subset completed in {time.time() - t0:.2f}s")

    new_by_id = {r["run_id"]: r for r in new_rows}
    old_full = [
        json.loads(line)
        for line in open(summary_dir / "full_results_pre_fixup5.jsonl_INVALID", encoding="utf-8")
        if line.strip()
    ]
    merged_full = [new_by_id.get(r["run_id"], r) for r in old_full]
    assert len(merged_full) == len(old_full)

    with open(summary_dir / "full_results.jsonl", "w", encoding="utf-8") as f:
        for r in merged_full:
            f.write(json.dumps(r) + "\n")

    d2_rows = [r for r in merged_full if r["drift_type"] in ("D2a", "D2b")]
    with open(summary_dir / "d2_split_results.jsonl", "w", encoding="utf-8") as f:
        for r in d2_rows:
            f.write(json.dumps(r) + "\n")

    d6_rows = [r for r in merged_full if r["drift_type"] == "D6"]
    with open(summary_dir / "d6_results.jsonl", "w", encoding="utf-8") as f:
        for r in d6_rows:
            f.write(json.dumps(r) + "\n")

    print(f"Updated full_results.jsonl ({len(merged_full)}), d2_split_results.jsonl ({len(d2_rows)}), d6_results.jsonl ({len(d6_rows)})")

    # 3. Held-out sweep for G4, G5, G7 (and re-run G1, G2, G3a cleanly so file is homogeneous)
    held_tasks = [
        (sc, g, "CP-B2", d, s)
        for g in ("G1", "G2", "G3a", "G4", "G5", "G7")
        for d in HELDOUT_DRIFTS
        for sc in scenarios
        for s in seeds
    ]

    def exec_held(item):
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

    print(f"Running {len(held_tasks)} held-out trials...")
    t1 = time.time()
    with ThreadPoolExecutor(max_workers=16) as ex:
        held_rows = list(ex.map(exec_held, held_tasks))
    print(f"Held-out sweep completed in {time.time() - t1:.2f}s")

    with open(summary_dir / "heldout_results.jsonl", "w", encoding="utf-8") as f:
        for r in held_rows:
            f.write(json.dumps(r) + "\n")
    print(f"Wrote {len(held_rows)} rows to {summary_dir / 'heldout_results.jsonl'}")


if __name__ == "__main__":
    main()
