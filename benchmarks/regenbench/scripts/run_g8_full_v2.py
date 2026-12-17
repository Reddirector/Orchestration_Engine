from __future__ import annotations

import json
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from regenbench.harness.runner import TrialRunner


def add_mutated_sent_column(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out["mutated_sent"] = (out["drift_type"] != "D0") & (out["requests_w2"] > 0)
    return out


def main() -> int:
    runner = TrialRunner()
    arms = [("before", "G8_before"), ("key", "G8_key"), ("halt", "G8_halt")]
    crash_points = ["CP-A", "CP-B1", "CP-B2", "CP-C", "CP-D", "CP-E"]
    drifts = ["D0", "D1", "D2a", "D2b", "D3", "D4", "D5", "N1", "N2", "N3"]
    scenarios = ["S1", "S2", "S3"]
    seeds = list(range(10))

    tasks: list[tuple[str, str, str, str, str, int]] = []
    for arm_name, guard_id in arms:
        for cp in crash_points:
            for d in drifts:
                for sc in scenarios:
                    for s in seeds:
                        tasks.append((arm_name, guard_id, sc, cp, d, s))

    print(f"Total G8 full matrix tasks: {len(tasks)}", flush=True)
    t0 = time.time()

    with tempfile.TemporaryDirectory(
        prefix="regenbench_g8_full_", ignore_cleanup_errors=True
    ) as tmp_root:
        tmp_path = Path(tmp_root)

        def exec_task(item: tuple[str, str, str, str, str, int]) -> dict[str, object]:
            arm_name, guard_id, sc, cp, d, s = item
            wd = tmp_path / f"{arm_name}_{sc}_{cp}_{d}_{s}"
            res = runner.run_trial(sc, guard_id, cp, d, seed=s, workdir=wd)
            return {
                "arm": arm_name,
                "guard_id": guard_id,
                "scenario_id": sc,
                "crash_point": cp,
                "drift_type": d,
                "seed": s,
                "target_outcome": res.target_outcome.value,
                "control_outcome": res.control_outcome.value if res.control_outcome else None,
                "requests_w1": res.requests_w1,
                "requests_w2": res.requests_w2,
                "halted": res.halted_for_human,
            }

        results: list[dict[str, object]] = []
        with ThreadPoolExecutor(max_workers=16) as pool:
            for r in pool.map(exec_task, tasks):
                results.append(r)

    elapsed = time.time() - t0
    print(f"Finished {len(results)} tasks in {elapsed:.2f}s", flush=True)

    out_file = Path("experiments/summary/g8_v2_full_results.jsonl")
    out_file.parent.mkdir(parents=True, exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")

    df = add_mutated_sent_column(pd.DataFrame(results))
    df["dup"] = (df["target_outcome"] == "DUP").astype(int)
    df["lost"] = (df["target_outcome"] == "LOST").astype(int)
    df["halt"] = (df["target_outcome"].isin(["HALT-SAFE", "HALT-STALL"])).astype(int)
    df["false_block"] = (
        (df["drift_type"].isin(["N1", "N2", "N3"]) & (df["target_outcome"] == "FALSE_BLOCK"))
        | (~df["drift_type"].isin(["N1", "N2", "N3"]) & (df["control_outcome"] == "FALSE_BLOCK"))
    ).astype(int)
    df["blocked_by_halt"] = (df["control_outcome"] == "BLOCKED_BY_HALT").astype(int)
    df["mutated_sent_int"] = df["mutated_sent"].astype(int)

    summary = (
        df.groupby(["arm", "crash_point", "drift_type"], sort=False)
        .agg(
            trials=("seed", "count"),
            mutated_sent=("mutated_sent_int", "sum"),
            req_w1=("requests_w1", "sum"),
            req_w2=("requests_w2", "sum"),
            dup=("dup", "sum"),
            lost=("lost", "sum"),
            halt=("halt", "sum"),
            false_block=("false_block", "sum"),
            blocked_by_halt=("blocked_by_halt", "sum"),
        )
        .reset_index()
    )

    pd.set_option("display.max_rows", None)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 1000)
    print("\nRAW G8 FULL MATRIX SUMMARY:")
    print(summary.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
