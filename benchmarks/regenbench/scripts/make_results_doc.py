#!/usr/bin/env python3
"""Generate docs/RESULTS.md directly from full_results.jsonl with per-variant outcomes (no Wilson CIs over repeats)."""
import json
from pathlib import Path

import pandas as pd


def get_variant(r: dict) -> str:
    dt = r["drift_type"]
    if not r.get("mutated", False):
        return "unmutated" if dt not in ("D0", "N3") else dt
    mut = r.get("mut_args", {})
    if dt == "D1":
        v = mut.get("amount")
        if isinstance(v, float):
            return "float"
        if isinstance(v, str):
            if v.startswith("$"):
                return "dollar_str"
            if "." in v:
                return "str_cents"
            return "int_str"
    elif dt == "D2a":
        return "key_reorder"
    elif dt == "D2b":
        return "string_padding"
    elif dt == "D6":
        return "batch_envelope"
    return "mutated"


def main():
    repo_root = Path(__file__).resolve().parent.parent
    summary_dir = repo_root / "experiments" / "summary"
    out_doc = repo_root / "docs" / "RESULTS.md"

    rows = [json.loads(line) for line in open(summary_dir / "full_results.jsonl", "r", encoding="utf-8") if line.strip()]
    for r in rows:
        gid = r["guard_id"]
        r["display_guard"] = "G7-rule (3-field rule, not an LLM analyzer)" if gid == "G7" else gid
        r["config"] = "workaround" if ("workaround" in gid or gid == "G3b") else "default"
        r["variant"] = (
            "D6 (post-hoc, not held-out for G4 and G7)"
            if r["drift_type"] == "D6"
            else get_variant(r)
        )
        if r["drift_type"] == "D6":
            r["drift_type"] = "D6 (post-hoc, not held-out for G4 and G7)"
        r["dup"] = int(r["target_outcome"] == "DUP")
        r["ok"] = int(r["target_outcome"] == "OK")
        r["halt"] = int(str(r["target_outcome"]).startswith("HALT"))
        r["lost"] = int(r["target_outcome"] == "LOST")
        r["false_block"] = int(r["target_outcome"] == "FALSE_BLOCK")

    df = pd.DataFrame(rows)

    guard_order = {
        "G0": 0,
        "G1": 1,
        "G1_workaround": 2,
        "G2": 3,
        "G3a": 4,
        "G3b": 5,
        "G4": 6,
        "G5": 7,
        "G6": 8,
        "G7-rule (3-field rule, not an LLM analyzer)": 9,
    }
    cp_order = {"CP-A": 0, "CP-B1": 1, "CP-B2": 2, "CP-C": 3, "CP-D": 4, "CP-E": 5}
    dt_order = {
        "D0": 0, "D1": 1, "D2a": 2, "D2b": 3, "D3": 4, "D4": 5,
        "D5": 6, "D6 (post-hoc, not held-out for G4 and G7)": 7, "N1": 8, "N2": 9, "N3": 10,
    }

    # Build CP-B2 per-variant table
    b2 = df[df["crash_point"] == "CP-B2"].copy()
    g_b2 = b2.groupby(["display_guard", "config", "drift_type", "variant"], as_index=False).agg(
        trials=("run_id", "count"),
        dup=("dup", "sum"),
        ok=("ok", "sum"),
        halt=("halt", "sum"),
        lost=("lost", "sum"),
        false_block=("false_block", "sum"),
    )
    g_b2["g_rank"] = g_b2["display_guard"].map(lambda x: guard_order.get(x, 99))
    g_b2["d_rank"] = g_b2["drift_type"].map(lambda x: dt_order.get(x, 99))
    g_b2 = g_b2.sort_values(["g_rank", "d_rank", "variant"]).drop(columns=["g_rank", "d_rank"])

    def df_to_md(table_df: pd.DataFrame) -> str:
        cols = list(table_df.columns)
        lines = ["| " + " | ".join(cols) + " |", "| " + " | ".join(["---"] * len(cols)) + " |"]
        for _, row in table_df.iterrows():
            lines.append("| " + " | ".join(str(row[c]) for c in cols) + " |")
        return "\n".join(lines)

    # Build N1-N3 false-block summary across all guards
    n_df = df[df["drift_type"].isin(["N1", "N2", "N3"])].groupby(["display_guard", "config", "drift_type"], as_index=False).agg(
        trials=("run_id", "count"),
        ok=("ok", "sum"),
        halt=("halt", "sum"),
        false_block=("false_block", "sum"),
    )
    n_df["g_rank"] = n_df["display_guard"].map(lambda x: guard_order.get(x, 99))
    n_df["d_rank"] = n_df["drift_type"].map(lambda x: dt_order.get(x, 99))
    n_df = n_df.sort_values(["g_rank", "d_rank"]).drop(columns=["g_rank", "d_rank"])

    # Build CP-A..CP-E outcome summary on D0 and D1
    cp_df = df[df["drift_type"].isin(["D0", "D1"])].groupby(["display_guard", "config", "crash_point", "drift_type", "variant"], as_index=False).agg(
        trials=("run_id", "count"),
        dup=("dup", "sum"),
        ok=("ok", "sum"),
        halt=("halt", "sum"),
        lost=("lost", "sum"),
    )
    cp_df["g_rank"] = cp_df["display_guard"].map(lambda x: guard_order.get(x, 99))
    cp_df["cp_rank"] = cp_df["crash_point"].map(lambda x: cp_order.get(x, 99))
    cp_df = cp_df.sort_values(["g_rank", "cp_rank", "drift_type", "variant"]).drop(columns=["g_rank", "cp_rank"])

    # Build held-out results table if present
    heldout_section = ""
    heldout_path = summary_dir / "heldout_results.jsonl"
    if heldout_path.exists():
        h_rows = [json.loads(line) for line in open(heldout_path, "r", encoding="utf-8") if line.strip()]
        for hr in h_rows:
            hr["display_guard"] = "G7-rule (3-field rule, not an LLM analyzer)" if hr["guard_id"] == "G7" else hr["guard_id"]
            if hr["drift_type"] == "D6":
                hr["drift_type"] = "D6 (post-hoc, not held-out for G4 and G7)"
            hr["dup"] = int(hr["target_outcome"] == "DUP")
            hr["ok"] = int(hr["target_outcome"] == "OK")
            hr["halt"] = int(str(hr["target_outcome"]).startswith("HALT"))
            hr["lost"] = int(hr["target_outcome"] == "LOST")
        hdf = pd.DataFrame(h_rows)
        hg = hdf.groupby(["display_guard", "drift_type"], as_index=False).agg(
            trials=("run_id", "count"),
            mutated=("mutated", "sum"),
            dup=("dup", "sum"),
            ok=("ok", "sum"),
            halt=("halt", "sum"),
            lost=("lost", "sum"),
        )
        hg["g_rank"] = hg["display_guard"].map(lambda x: guard_order.get(x, 99))
        hg = hg.sort_values(["g_rank", "drift_type"]).drop(columns=["g_rank"])
        heldout_section = f"""
---

## 4. Held-Out Mutator Evaluation — Clean Checkout of `guards-frozen-v3` (held-out for guard logic after v3, mutators seen)

Evaluated from a clean detached checkout of tag `guards-frozen-v3` (`c4a06aa`) -> `experiments/summary/heldout_results.jsonl`. *(Label: held-out for guard logic after v3, mutators seen.)*

{df_to_md(hg)}
"""

    fwd_section = ""
    fwd_path = summary_dir / "forwarding_arms_results.jsonl"
    if fwd_path.exists():
        fw_rows = [json.loads(line) for line in open(fwd_path, "r", encoding="utf-8") if line.strip()]
        for fr in fw_rows:
            fr["variant"] = get_variant(fr)
            fr["dup"] = int(fr["target_outcome"] == "DUP")
            fr["ok"] = int(fr["target_outcome"] == "OK")
            fr["halt"] = int(str(fr["target_outcome"]).startswith("HALT"))
            fr["lost"] = int(fr["target_outcome"] == "LOST")
        fw_df = pd.DataFrame(fw_rows)
        fw_g = fw_df.groupby(["guard_id", "drift_type", "variant"], as_index=False).agg(
            trials=("run_id", "count"),
            dup=("dup", "sum"),
            ok=("ok", "sum"),
            halt=("halt", "sum"),
            lost=("lost", "sum"),
        )
        fwd_section = f"""
---

## 4c. Server-Key Forwarding Confound Controls (`G1-fwd`, `G2-fwd` at CP-B2; `G3a-fwd` NOT RUN)

- **`G1-fwd` (`call4agents==0.7.2`):** Uses `@call4agents.effect(idempotent_for=3600.0)` and `call4agents.idempotency_key()` forwarded as `Idempotency-Key` -> converts unmutated `HALT-SAFE` trials to `OK`, while mutated trials remain `DUP` because `call4agents` hashes exact unnormalized arguments.
- **`G2-fwd` (`agentraas==0.16.0`):** Uses `agentraas.local.exactly_once` with its documented `idempotency_key` parameter injection (`ar-...`). On `CP-B1` exception (`store.release`), retries deduplicate on the server (`OK`), while on `CP-B2` (`os._exit`), stale `_PENDING` SQLite rows raise `InFlightError` (`HALT-SAFE` on unmutated, `DUP` on mutated).
- **`G3a-fwd` (`idempotent-tools==0.1.1`):** **NOT RUN** — installed `idempotent_tools/decorator.py` exposes no `idempotency_key()` accessor and pops caller `idempotency_key`.
- **Isolating Comparison (`G4` vs `G6` at `CP-B2`):** Both forward keys to the same atomic server cache; `G6` (raw args hash) leaks `DUP` on 100% of mutated `D1, D2b, D3, D4, D5, D6`, whereas `G4` (normalized declared intent) gives `0 DUP` on `D1, D2b, D4, D5, D6` (`10 DUP / 10 OK` on `D3`).

{df_to_md(fw_g)}
"""

    frozen_section = ""
    frozen_invalid_path = summary_dir / "heldout_results_frozen_pre_fixup5.jsonl_INVALID"
    if frozen_invalid_path.exists():
        frozen_section = """
---

## 4b. Pre-Fixup5 `G4`/`G5`/`G6`/`G7` Results Marked INVALID

All `G4`, `G5`, `G6`, and `G7` results recorded before Fix-up #5 — including `experiments/summary/full_results_pre_fixup5.jsonl_INVALID`, `experiments/summary/d2_split_pre_fixup5.jsonl_INVALID`, `experiments/summary/d6_pre_fixup5.jsonl_INVALID`, `experiments/summary/heldout_results_pre_fixup5.jsonl_INVALID`, and `experiments/summary/heldout_results_frozen_pre_fixup5.jsonl_INVALID` (as well as the pre-fixup5 `heldout_results_frozen.jsonl` snapshot) — are **INVALID** due to the pre-lookup `G4` `"reconciled_existing"` stub, non-forwarded `G5` step key, missing `G7` service lookup, and post-response `server.py` cache write (`G6` `CP-B1`). Section 1–4 above reflect the post-fixup5 re-run for `G4`–`G7` (and `G1`–`G3a` `D1`).
"""

    doc = f"""# RegenBench: Empirical Findings & Results Report

**Status:** Completed ({len(df)} multi-process trials in `experiments/summary/full_results.jsonl`)
**Environment:** Linux (x86_64), CPython 3.12.13, SQLite WAL mode, pinned packages: `call4agents==0.7.2`, `agentraas==0.16.0`, `idempotent-tools==0.1.1`.

*(All synthetic cells below report exact per-variant outcome counts rather than Wilson confidence intervals over deterministic repeats. Third-party guard results `G1`, `G2`, `G3a` remain preliminary. Prior `G4`–`G7` results in `*_pre_fixup5.jsonl_INVALID` are INVALID.)*

---

## 1. Per-Variant Outcomes at CP-B2 (Default and Documented-Workaround Configs)

{df_to_md(g_b2)}

---

## 2. Negative Control False-Block Results (N1, N2, N3 at CP-B2)

{df_to_md(n_df)}

- On `N1` (same business ID, altered `amount`), business-ID workaround configs (`G1_workaround`, `G3b`) and `G7-rule (3-field rule, not an LLM analyzer)` false-block 10 of 30 trials (all `S1` payment calls), whereas `G1, G2, G3a, G4, G6` execute cleanly (`30/30 OK`).
- On `N3` (explicit second request with identical payload), every idempotency guard blocks or halts `30/30` (`FALSE_BLOCK` by the commit-only oracle); only `G0` executes `30/30`.
- `G5` (`StepKeyGuard`) false-blocks `30/30` on `N1`, `N2`, and `N3` (**same step position**): `worker2` resets `_step_counter = 0` on resume and collides with step `0` (`step_key` matches `worker1` -> server `idempotency_cache` hit), whereas distinct `control_step` receives `step_idx = 1` (`0/30 FALSE_BLOCK`).

---

## 3. Outcomes Across Crash Points CP-A to CP-E (D0 and D1 Per-Variant)

{df_to_md(cp_df)}

### Key Cross-Crash-Point Findings & Post-Fixup5 Guard Behavior
- **D0 Control (`G4`, `G5`, `G6`, `G7`):** Across all 6 crash points (`CP-A` to `CP-E`), `G4` (real `/lookup` reconciliation on `INTENT`/`DOUBT`), `G5` (step-key forwarded as `Idempotency-Key` + unfinished-step re-execution through atomic server cache), `G6` (atomic server `effects` + `idempotency_cache` SQLite transaction), and `G7-rule` (service `/lookup` before replay) all achieve `30/30 OK` (`1` commit, `0` `DUP`, `0` `LOST`).
- **CP-A (pre-service crash):** `G1`, `G1_workaround`, `G2`, `G3a`, and `G3b` halt (`30/30 HALT-STALL`). `G4`, `G5`, `G6`, and `G7-rule` query/re-execute cleanly (`30/30 OK`).
- **CP-B1 (service closes socket after commit):** `G3a` and `G3b` duplicate (`30/30 DUP` on `D0` because `idempotent-tools==0.1.1` releases the slot on exception). `G1`, `G1_workaround`, and `G2` halt (`HALT-SAFE`) on unmutated calls. `G4`, `G5`, `G6`, and `G7-rule` recover via lookup or transactional server idempotency cache (`30/30 OK` on `D0`).

---

## 5. Natural Drift (Mode M) and G8 Status
- See `docs/MODE_M.md`, `docs/audit_sheet.csv` (100 blind pairs for human audit), `scripts/audit_agreement.py`, and `experiments/summary/mode_m_v4_pairs.jsonl` (`llama3.2:3b`) and `experiments/summary/mode_m_qwen3_0_6b_pairs.jsonl` (`qwen3:0.6b`). Paid frontier API checks remain `NOT RUN`.
- `G8` (orchestration engine adapter): results remain `NOT VALIDATED`; see `experiments/summary/g8a_results.jsonl` and `experiments/summary/g8b_results.jsonl`.
{heldout_section}{fwd_section}{frozen_section}"""
    out_doc.write_text(doc, encoding="utf-8")
    print(f"Generated {out_doc} ({len(doc.splitlines())} lines)")


if __name__ == "__main__":
    main()
