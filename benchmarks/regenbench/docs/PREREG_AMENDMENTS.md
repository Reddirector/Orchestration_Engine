# PREREG_AMENDMENTS.md

**Date:** 2026-12-05
**Document:** Methodological amendments and deviations from `docs/PREREG.md` (`prereg-v1`).

## Matrix Deviations & Amendments Table

| Item | PREREG Specification (Line) | Executed Matrix (`full_results.jsonl` & `pilot_results.jsonl`) | Reason / Documentation of Deviation |
|---|---|---|---|
| **Sample Size / Seeds per Cell** | Line 31: "Seeds per cell: 20 distinct seeds per (guard, scenario, drift_type) cell for the pilot sweep." | `pilot_results.jsonl`: 30 seeds/scenario on `D0, D1, D4` (`G0, G1, G2, G3a, G5`) and 10 seeds/scenario on `D2, D3, D5` (`G0-G5, G7`). `full_results.jsonl`: **10 distinct seeds per scenario** (`30 trials` per guard x crash_point x drift cell across `S1, S2, S3`) across all 210 cells (6,300 trials). | Deterministic mutators produce identical guard outcomes per scenario/variant once a variant is covered; reduced repeats from 20 to 10 seeds/scenario when expanding to 6 crash points and 10 guard configs, and reported per-variant outcomes directly rather than Wilson intervals over repeats. |
| **Crash Points** | Line 29: "Crash Points: CP-B2 (Hard OS worker kill after service commit)" | `full_results.jsonl` executes **all crash points `CP-A`, `CP-B1`, `CP-B2`, `CP-C`, `CP-D`, `CP-E`** on `D0` and `D1` across all 10 guard configurations (`G0, G1, G1_workaround, G2, G3a, G3b, G4, G5, G6, G7`). Drift types `D2a, D2b, D3, D4, D5, D6` and controls `N1, N2, N3` run at `CP-B2`. | Extended beyond pilot `CP-B2` to capture pre-service crashes (`CP-A`, where `G4`/`G5`/`G7` lose effects), service-side connection drops (`CP-B1`), post-response crashes (`CP-C`, `CP-D`), and slow-timeout retries (`CP-E`). |
| **Guard Configurations** | Line 27: `G0 (none), G1_workaround, G2_workaround, G3b, G5 (stepkey), G6 (server_key)` plus Section 1 `G1, G2, G3a, G4` | `full_results.jsonl` runs `G0, G1, G1_workaround, G2, G3a, G3b, G4, G5, G6, G7`. **`G2_workaround` is NOT RUN** locally. | Added `G7-rule (3-field rule, not an LLM analyzer)` baseline. `G2_workaround` was omitted because `agentraas==0.16.0` local Python client has no per-call field-subset key API (`DedupRule.fields` requires the remote SaaS gateway and has no local equivalent). |
| **Drift Taxonomy & Split** | Line 30 (Pilot): `D0, D1, D4`; Section 1: `D1` to `D5` | `full_results.jsonl` executes `D0, D1, D2a (key reorder), D2b (string padding), D3, D4, D5, D6 (post-hoc, not held-out for G4 and G7)`. `pilot_results.jsonl` ran unsplit `D2` (`_metadata` noise). Held-out `HeldOutMutator` (`D1_new_*` to `D5_new_*`, plus `D6`) runs against both `HEAD` (`heldout_results.jsonl`) and the frozen `guards-frozen` `9e7efc1` worktree (`heldout_results_frozen.jsonl`). | `D2` was split into `D2a` and `D2b` to isolate canonical key ordering from whitespace padding. `D6` was added post-hoc; `G4` (`normalize.py`) and `G7` (`analyzer.py`) were edited after `guards-frozen` (`9e7efc1`) to unwrap `batch` (`to` lowercasing was already present at `9e7efc1`). On `guards-frozen`, both `G4` and `G7` got `30/30 DUP` on `D6`. |
| **Negative Controls** | Line 11: "false-block rate on negative controls N1 and N2 below 1.0%" | Evaluated `N1`, `N2`, and ambiguous repeat control `N3` at `CP-B2` across **every** executed guard (`G0, G1, G1_workaround, G2, G3a, G3b, G4, G5, G6, G7`). | Added `N3` to test distinct explicit second requests sharing identical arguments. `G5` (`StepKeyGuard`) controls `N1`–`N3` are labeled **same step position** (`worker2` resets `_step_counter = 0` and collides with step `0`). |
| **Natural Drift (Phase 4 / Mode M)** | Line 10 & 20: Natural drift across local models and capped frontier-model check | Executed `llama3.2:3b` (1,080 calls / 900 pairs) and `qwen3:0.6b` (`think: False`, 540 calls / 450 pairs). **Frontier-model check: NOT RUN** (cost estimate only; awaiting user authorization). | Local `llama3.2:3b` (`Q4_K_M`) and `qwen3:0.6b` (`Q4_K_M`) ran via Ollama CPU inference; frontier paid API calls withheld per no-paid-call rule. |

## Pre-Fixup5 `G4`/`G5`/`G6`/`G7` Invalidation & Changed Cells

- **All pre-fixup5 `G4`, `G5`, `G6`, and `G7` results are INVALID** and archived in `experiments/summary/full_results_pre_fixup5.jsonl_INVALID`, `experiments/summary/d2_split_pre_fixup5.jsonl_INVALID`, `experiments/summary/d6_pre_fixup5.jsonl_INVALID`, `experiments/summary/heldout_results_pre_fixup5.jsonl_INVALID`, and `experiments/summary/heldout_results_frozen_pre_fixup5.jsonl_INVALID`.
- Tag `guards-frozen-v2` (`3e02ac8`) is superseded by **`guards-frozen-v3` (`c4a06aa`)**, created after Fix-up #5 and the `G1-fwd`/`G2-fwd` server-key forwarding arms (`G3a-fwd`: `NOT RUN`, no forwarding option in `idempotent-tools==0.1.1`). No guard code was modified after `guards-frozen-v3`, and `experiments/summary/heldout_results.jsonl` was re-executed from a clean detached checkout of `guards-frozen-v3` (**held-out for guard logic after v3, mutators seen**).
- **Changed `G4`–`G7` cells (`full_results_pre_fixup5.jsonl_INVALID` -> post-fixup5 `full_results.jsonl`):**

| Guard | Crash Point | Drift Type | Old (`_pre_fixup5.jsonl_INVALID`) | New (`full_results.jsonl`) | Trials Changed |
|---|---|---|---|---|---|
| G4 | CP-A | D0 | 30 LOST | 30 OK | 30 |
| G4 | CP-A | D1 | 30 LOST | 30 OK | 30 |
| G4 | CP-B1 | D0 | 30 DUP | 30 OK | 30 |
| G4 | CP-B1 | D1 | 30 DUP | 30 OK | 30 |
| G5 | CP-A | D0 | 30 LOST | 30 OK | 30 |
| G5 | CP-A | D1 | 30 LOST | 30 OK | 30 |
| G6 | CP-B1 | D0 | 30 DUP | 30 OK | 30 |
| G6 | CP-B1 | D1 (S2/S3 unmutated) | 20 DUP (+10 S1 DUP) | 20 OK (+10 S1 DUP) | 20 |
| G7 | CP-A | D0 | 30 LOST | 30 OK | 30 |
| G7 | CP-A | D1 | 30 LOST | 30 OK | 30 |

## Harness Halted-Flag Fix: Changed `G1`/`G2`/`G3a` Unmutated `D1` Cells (`pre_regen_INVALID` vs New Re-Run)

After `guards-frozen` (`9e7efc1`), the harness halted-flag / `sys.exit(42)` fix converted uncertain pre-commit/in-doubt unmutated retries (`CP-B1`, `CP-B2`, `CP-C`) from `OK` to `HALT-SAFE` (`160` rows across `8 (guard, crash_point)` cells in `full_results.jsonl`, plus `27` held-out `CP-B2` cells vs `heldout_results_frozen_pre_fixup5.jsonl_INVALID`):

| Dataset | Guard | Crash Point | Drift Type (Unmutated Subset) | Old Outcome | New Outcome | Count |
|---|---|---|---|---|---|---|
| `full_results` | G1 | CP-B1 | D1 (S2, S3 unmutated) | 20 OK | 20 HALT-SAFE | 20 |
| `full_results` | G1 | CP-B2 | D1 (S2, S3 unmutated) | 20 OK | 20 HALT-SAFE | 20 |
| `full_results` | G1 | CP-C | D1 (S2, S3 unmutated) | 20 OK | 20 HALT-SAFE | 20 |
| `full_results` | G2 | CP-B1 | D1 (S2, S3 unmutated) | 20 OK | 20 HALT-SAFE | 20 |
| `full_results` | G2 | CP-B2 | D1 (S2, S3 unmutated) | 20 OK | 20 HALT-SAFE | 20 |
| `full_results` | G2 | CP-C | D1 (S2, S3 unmutated) | 20 OK | 20 HALT-SAFE | 20 |
| `full_results` | G3a | CP-B2 | D1 (S2, S3 unmutated) | 20 OK | 20 HALT-SAFE | 20 |
| `full_results` | G3a | CP-C | D1 (S2, S3 unmutated) | 20 OK | 20 HALT-SAFE | 20 |
| `heldout` | G1, G2, G3a | CP-B2 | `D1_new_{fraction,leading_zeros,scientific}` | 20 OK (per cell) | 20 HALT-SAFE (per cell) | 9 cells (180 rows) |
| `heldout` | G1, G2, G3a | CP-B2 | `D3_new_{conversational,formal,terse}` | 10 OK (per cell) | 10 HALT-SAFE (per cell) | 9 cells (90 rows) |
| `heldout` | G1, G2, G3a | CP-B2 | `D5_new_{plus_tagging,trailing_period,url_encoding}` | 20 OK (per cell) | 20 HALT-SAFE (per cell) | 9 cells (180 rows) |
