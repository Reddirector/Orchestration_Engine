from __future__ import annotations

import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from regenbench.harness.runner import TrialRunner


def main() -> int:
    runner = TrialRunner()
    arms = [
        ("step_key", "G8_key"),
        ("payload_key", "G8c_payload"),
        ("intent_key", "G8c_intent"),
        ("step_key_conflict", "G8c_conflict"),
    ]
    crash_points = ["CP-A", "CP-B1", "CP-B2", "CP-C", "CP-D", "CP-E"]
    drifts = ["D0", "D1", "D2a", "D2b", "D3", "D4", "D5", "N1", "N2", "N3"]
    scenarios = ["S1", "S2", "S3"]
    seeds = list(range(10))

    tasks = [
        (arm_name, guard_id, cp, drift, sc, seed)
        for arm_name, guard_id in arms
        for cp in crash_points
        for drift in drifts
        for sc in scenarios
        for seed in seeds
    ]
    print(f"Total G8c tasks: {len(tasks)}", flush=True)
    t0 = time.time()

    with tempfile.TemporaryDirectory(prefix="g8c_", ignore_cleanup_errors=True) as tmp:
        tp = Path(tmp)

        def run_one(item: tuple[str, str, str, str, str, int]) -> dict[str, object]:
            arm_name, guard_id, cp, drift, sc, seed = item
            res = runner.run_trial(
                sc,
                guard_id,
                cp,
                drift,
                seed=seed,
                workdir=tp / f"{arm_name}_{cp}_{drift}_{sc}_{seed}",
            )
            return {
                "arm": arm_name,
                "crash_point": cp,
                "drift": drift,
                "seed": seed,
                "req_w1": res.requests_w1,
                "req_w2": res.requests_w2,
                "dup": int(res.target_outcome.value == "DUP"),
                "lost": int(res.target_outcome.value == "LOST"),
                "false_block": int(res.target_outcome.value == "FALSE_BLOCK"),
                "halt": int(res.target_outcome.value in ("HALT-SAFE", "HALT-STALL")),
            }

        with ThreadPoolExecutor(max_workers=16) as pool:
            rows = list(pool.map(run_one, tasks))

    print(f"Finished {len(rows)} tasks in {time.time() - t0:.1f}s", flush=True)
    df = pd.DataFrame(rows)

    def _group(d: str) -> str:
        if d == "D0":
            return "D0 (identical)"
        if d.startswith("D"):
            return "D1-D5 (reworded)"
        return "N1-N3 (changed)"

    df["bucket"] = df["drift"].map(_group)
    pd.set_option("display.max_rows", None)
    pd.set_option("display.max_columns", None)
    pd.set_option("display.width", 1000)

    print("\n=== G8c BY ARM + CRASH POINT + BUCKET ===")
    summary = (
        df.groupby(["arm", "crash_point", "bucket"], sort=False)
        .agg(
            trials=("seed", "count"),
            req_w1=("req_w1", "sum"),
            req_w2=("req_w2", "sum"),
            dup=("dup", "sum"),
            lost=("lost", "sum"),
            false_block=("false_block", "sum"),
            halt=("halt", "sum"),
        )
        .reset_index()
    )
    print(summary.to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
