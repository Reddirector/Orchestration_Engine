# RegenBench Limitations

All limitations below describe the evaluated scope as of `guards-frozen-v3` (`c4a06aa`) and branch `feat/mode-m`.

## 1. Single Crash Point per Matrix Cell (`CP-B2`)
- Full crash-point sweeps (`CP-A`, `CP-B1`, `CP-B2`, `CP-C`, `CP-D`, `CP-E`) were executed only for `D0` and `D1`.
- Drift dimensions `D2a`, `D2b`, `D3`, `D4`, `D5`, `D6`, negative controls `N1`–`N3`, server-key forwarding arms (`G1-fwd`, `G2-fwd`), and the `HeldOutMutator` evaluation ran at a single crash point (**`CP-B2`** only).

## 2. Per-Variant Synthetic Outcomes Are Not Empirical Drift Rates
- Synthetic runs in `full_results.jsonl` and `heldout_results.jsonl` use deterministic programmatic mutators over repeated seeds (`10` seeds per scenario = `30` trials per guard × crash_point × drift cell).
- Outcomes are deterministic per `(scenario, variant, guard, crash_point)` configuration and are reported as exact per-variant counts rather than empirical drift rates or confidence intervals over repeats.

## 3. Argument-Blind Guards (`G5` and `G7-rule`) and Negative Control Failures (`N1`–`N3`)
- **`G5` (`StepKeyGuard`)** keys solely on `"{run_id}:{step_idx}:{tool_name}"` and ignores arguments completely. Because `worker2` resets `_step_counter = 0` on resume, any second call at step position `0` hits step `0`'s completed slot and server `idempotency_cache`:
  - `G5` `N1`: `30/30 FALSE_BLOCK` (`0 OK`)
  - `G5` `N2`: `30/30 FALSE_BLOCK` (`0 OK`)
  - `G5` `N3`: `30/30 FALSE_BLOCK` (`0 OK`)
  *(These `G5` control blocks reflect same-step-position reuse rather than semantic argument comparison.)*
- **`G7-rule` (3-field rule, not an LLM analyzer)** checks only `order_id` (`S1`), lowercased `to` (`S2`), or `customer_id` (`S3`), ignoring `amount`, `subject`, `body`, `title`, and `currency`:
  - `G7-rule` `N1`: `10/30 FALSE_BLOCK` (`20 OK`; all `10` `S1` payment calls with altered `amount` share `order_id`)
  - `G7-rule` `N2`: `0/30 FALSE_BLOCK` (`30 OK`)
  - `G7-rule` `N3`: `30/30 FALSE_BLOCK` (`0 OK`)
- For comparison on `N1`–`N3` at `CP-B2`: `G0` gets `0/30 FALSE_BLOCK` on `N1, N2, N3`; `G1, G2, G3a, G4, G6` get `0/30 FALSE_BLOCK` on `N1` and `N2` and `30/30 FALSE_BLOCK` on `N3`; `G1_workaround` and `G3b` get `10/30 FALSE_BLOCK` on `N1`, `0/30` on `N2`, and `30/30 FALSE_BLOCK` on `N3`.

## 4. Same-Author Mutators, Keyword Normalization Limits, and Held-Out Scope
- Both `DriftMutator` (`src/regenbench/drift/mutators.py`) and `HeldOutMutator` (`src/regenbench/drift/heldout_mutators.py`) were authored by the benchmark/guard author rather than an independent third party.
- **`D6`** (`batch_envelope`) is a post-hoc stress test (`D6 (post-hoc, not held-out for G4 and G7)`).
- After Fix-up #5 fixes (`ledger.py`, `server.py`, `G4`, `G5`, `G7`) and forwarding arms (`G1-fwd`, `G2-fwd`), the held-out suite (`heldout_results.jsonl`) was re-run from a clean checkout of tag `guards-frozen-v3` (`c4a06aa`) and is labeled **`held-out for guard logic after v3, mutators seen`**.
- **`G4` free-text keyword limit:** `normalize_declared_args` ([normalize.py](src/regenbench/guards/intentguard/normalize.py)) uses substring checks (`"invoice"` in `subject` for `S2`; `"billing"` or `"refund"` in `title` for `S3`). Conversational/formal prefixes (`D3_new_conversational`, `D3_new_formal`) preserve `"invoice"` (`0 DUP`), whereas `D3_new_terse` truncates to 10 characters (`"Your invoi"`, `10/10` `S2` mismatches -> `10 DUP`). Conversely, distinct emails whose subjects both contain `"invoice"` collapse to the same intent key (`tests/test_g4_paraphrase_limits.py`).

## 5. CPU-Only Mode M With Small Samples and Unrun Frontier Check
- All Mode M calls ran locally on a single host under **CPU-only inference** (`ollama ps`: `PROCESSOR: 100% CPU`; `nvidia-smi` failed with no GPU driver communication).
- Sample sizes are small: `llama3.2:3b` (`Q4_K_M`, 20 prompts per scenario = 1,080 calls / 900 pairs) and `qwen3:0.6b` (`Q4_K_M`, `think: false`, 10 prompts per scenario = 540 calls / 450 pairs). Larger local models (such as 8B+) were not evaluated after removing `qwen3:8b`.
- Paid frontier-model evaluations remain **`NOT RUN`** (`docs/MODE_M.md` lists token-based estimates only; Gate 2 remains open).

## 6. Guard Configurations `NOT RUN`
- **`G2_workaround`:** **`NOT RUN`** locally (`agentraas==0.16.0` local Python library mode exposes no per-call `DedupRule.fields` subset API).
- **`G3a-fwd`:** **`NOT RUN`** (`idempotent-tools==0.1.1` `decorator.py` pops caller `idempotency_key` and exposes no key-forwarding accessor or parameter injection).
- **`G8` engine adapter:** Revalidated in [G8_RESULTS.md](G8_RESULTS.md). The old `g8a_results.jsonl` and `g8b_results.jsonl` files are superseded.

## 7. Blind Classifier Audit Not Yet Human-Labeled
- `docs/audit_sheet.csv` holds `100` sampled Mode M pairs (`50` `llama3.2:3b`, `50` `qwen3:0.6b`) with no classifier column and empty `human_label` values (`0/100` labeled).
- Human accuracy, Cohen's kappa, and confusion matrix (`scripts/audit_agreement.py`) are **`NOT RUN`** until human labels are entered, and `check g` (`gold-v1`) in `scripts/verify_results.py` fails cleanly as expected until `gold-v1` is tagged.

## 8. Infrastructure Scope
- All synthetic trials ran on a single local Linux host against in-process SQLite-backed mock HTTP services (`MockServicesServer`), not live external payment, email, or ticketing APIs.
