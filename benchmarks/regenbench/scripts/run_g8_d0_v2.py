from __future__ import annotations

import json
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from regenbench.harness.runner import TrialRunner


def main() -> int:
    runner = TrialRunner()
    arms = [("before", "G8_before"), ("key", "G8_key"), ("halt", "G8_halt")]
    crash_points = ["CP-A", "CP-B1", "CP-B2", "CP-C", "CP-D", "CP-E"]
    scenarios = ["S1", "S2", "S3"]
    seeds = list(range(10))

    tasks: list[tuple[str, str, str, str, int]] = []
    for arm_name, guard_id in arms:
        for cp in crash_points:
            for sc in scenarios:
                for s in seeds:
                    tasks.append((arm_name, guard_id, sc, cp, s))

    print(f"Total G8 D0 tasks: {len(tasks)}", flush=True)
    t0 = time.time()

    with tempfile.TemporaryDirectory(
        prefix="regenbench_g8_d0_", ignore_cleanup_errors=True
    ) as tmp_root:
        tmp_path = Path(tmp_root)

        def exec_task(item: tuple[str, str, str, str, int]) -> dict[str, object]:
            arm_name, guard_id, sc, cp, s = item
            wd = tmp_path / f"{arm_name}_{sc}_{cp}_D0_{s}"
            res = runner.run_trial(sc, guard_id, cp, "D0", seed=s, workdir=wd)
            eng_w1 = (wd / "engine_file_w1.txt").read_text(encoding="utf-8").strip()
            eng_w2 = (wd / "engine_file_w2.txt").read_text(encoding="utf-8").strip()
            return {
                "arm": arm_name,
                "guard_id": guard_id,
                "scenario_id": sc,
                "crash_point": cp,
                "drift_type": "D0",
                "seed": s,
                "target_outcome": res.target_outcome.value,
                "control_outcome": res.control_outcome.value if res.control_outcome else None,
                "requests_w1": res.requests_w1,
                "requests_w2": res.requests_w2,
                "halted": res.halted_for_human,
                "engine_w1": eng_w1,
                "engine_w2": eng_w2,
            }

        results: list[dict[str, object]] = []
        with ThreadPoolExecutor(max_workers=16) as pool:
            for r in pool.map(exec_task, tasks):
                results.append(r)

    elapsed = time.time() - t0
    print(f"Finished {len(results)} tasks in {elapsed:.2f}s", flush=True)

    df = pd.DataFrame(results)
    print("\nENGINE IMPORTS PER ARM:")
    for arm_name, grp in df.groupby("arm", sort=False):
        print(f"  {arm_name}: w1={sorted(grp['engine_w1'].unique())} w2={sorted(grp['engine_w2'].unique())}")

    df["dup"] = (df["target_outcome"] == "DUP").astype(int)
    df["lost"] = (df["target_outcome"] == "LOST").astype(int)
    df["halt"] = (df["target_outcome"].isin(["HALT-SAFE", "HALT-STALL"])).astype(int)
    df["false_block"] = (df["control_outcome"] == "FALSE_BLOCK").astype(int)
    df["blocked_by_halt"] = (df["control_outcome"] == "BLOCKED_BY_HALT").astype(int)

    summary = (
        df.groupby(["arm", "crash_point"], sort=False)
        .agg(
            trials=("seed", "count"),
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
    print("\nRAW G8 D0 SUMMARY TABLE:")
    print(summary.to_string(index=False))

    d0_bad = df[
        df["arm"].isin(["key", "halt"])
        & ((df["dup"] > 0) | (df["lost"] > 0))
    ]
    if not d0_bad.empty:
        print("\nD0 INVARIANT VIOLATION FOR key/halt:", file=sys.stderr)
        print(d0_bad.to_string(index=False), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
