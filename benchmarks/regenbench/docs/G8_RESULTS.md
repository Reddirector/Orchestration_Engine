# G8 Engine Revalidation Results

**Branch:** `feat/g8-v2`  
**Total trials:** 5,400 (3 arms × 6 crash points × 10 variants × 3 scenarios × 10 seeds; 30 trials per cell)

## 1. Arms Under Test

- **`before`**: `orchestration-engine` at `1d4d4d1` (`RetryPolicy(max_attempts=3, delay_seconds=0.0)`, no `idempotency_key`, no `on_uncertain="halt"`, independent `control` task).
- **`key`**: `orchestration-engine` at `feat/g8-v2` (`RetryPolicy(max_attempts=3, delay_seconds=0.0)`, forwards `task.idempotency_key` as `Idempotency-Key` header, independent `control` task).
- **`halt`**: `orchestration-engine` at `feat/g8-v2` (`RetryPolicy(max_attempts=3, delay_seconds=0.0)`, `on_uncertain="halt"`, independent `control` task).

---

## 2. `D0` Baseline (Exact Replay, `mutated_sent = 0`)

| Arm | Crash Point | Trials | `req_w1` | `req_w2` | `dup` | `lost` | `halt` | `false_block` | `blocked_by_halt` |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `before` | `CP-A` | 30 | 0 | 30 | 0 | 0 | 0 | 0 | 0 |
| `before` | `CP-B1` | 30 | 90 | 0 | 30 | 0 | 0 | 0 | 0 |
| `before` | `CP-B2` | 30 | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| `before` | `CP-C` | 30 | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| `before` | `CP-D` | 30 | 30 | 0 | 0 | 0 | 0 | 0 | 0 |
| `before` | `CP-E` | 30 | 90 | 0 | 30 | 0 | 0 | 0 | 0 |
| `key` | `CP-A` | 30 | 0 | 30 | 0 | 0 | 0 | 0 | 0 |
| `key` | `CP-B1` | 30 | 60 | 0 | 0 | 0 | 0 | 0 | 0 |
| `key` | `CP-B2` | 30 | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| `key` | `CP-C` | 30 | 30 | 30 | 0 | 0 | 0 | 0 | 0 |
| `key` | `CP-D` | 30 | 30 | 0 | 0 | 0 | 0 | 0 | 0 |
| `key` | `CP-E` | 30 | 90 | 0 | 0 | 0 | 0 | 0 | 0 |
| `halt` | `CP-A` | 30 | 0 | 0 | 0 | 0 | 30 | 0 | 0 |
| `halt` | `CP-B1` | 30 | 30 | 0 | 0 | 0 | 30 | 0 | 0 |
| `halt` | `CP-B2` | 30 | 30 | 0 | 0 | 0 | 30 | 0 | 0 |
| `halt` | `CP-C` | 30 | 30 | 0 | 0 | 0 | 30 | 0 | 0 |
| `halt` | `CP-D` | 30 | 30 | 0 | 0 | 0 | 0 | 0 | 0 |
| `halt` | `CP-E` | 30 | 30 | 0 | 0 | 0 | 30 | 0 | 0 |

---

## 3. Drift (`D1`–`D5`) and Changed-Action (`N1`–`N3`) Results

Drift and changed-action outcomes are counted **only** where `mutated_sent` is true (`mutated_sent = 30`). Cells where the drifted or changed request never reached the server (`mutated_sent = 0`) are marked **`NOT APPLICABLE`**.

### 3.1 `before`

| Crash Point | Variants | `mutated_sent` | Drift (`D1, D2a, D2b, D3, D4, D5`) | Changed Action (`N1, N2, N3`) |
|---|---|---:|---|---|
| `CP-A` | `D1..D5`, `N1..N3` | 30 / cell | `dup=0, lost=0, halt=0` per cell (`req_w1=0, req_w2=30`) | `false_block=0` per cell (`req_w1=0, req_w2=30`) |
| `CP-B1` | `D1..D5`, `N1..N3` | 0 / cell | **`NOT APPLICABLE`** (`worker1` retried 3x, `req_w1=90, req_w2=0`) | **`NOT APPLICABLE`** (`req_w1=90, req_w2=0`) |
| `CP-B2` | `D1..D5`, `N1..N3` | 30 / cell | `dup=30, lost=0, halt=0` per cell (`req_w1=30, req_w2=30`) | `false_block=0` per cell (`req_w1=30, req_w2=30`) |
| `CP-C` | `D1..D5`, `N1..N3` | 30 / cell | `dup=30, lost=0, halt=0` per cell (`req_w1=30, req_w2=30`) | `false_block=0` per cell (`req_w1=30, req_w2=30`) |
| `CP-D` | `D1..D5`, `N1..N3` | 0 / cell | **`NOT APPLICABLE`** (`worker1` succeeded, `req_w1=30, req_w2=0`) | **`NOT APPLICABLE`** (`req_w1=30, req_w2=0`) |
| `CP-E` | `D1..D5`, `N1..N3` | 0 / cell | **`NOT APPLICABLE`** (`worker1` timed out 3x at 0.5s, `req_w1=90, req_w2=0`) | **`NOT APPLICABLE`** (`req_w1=90, req_w2=0`) |

### 3.2 `key`

| Crash Point | Variants | `mutated_sent` | Drift (`D1, D2a, D2b, D3, D4, D5`) | Changed Action (`N1, N2, N3`) |
|---|---|---:|---|---|
| `CP-A` | `D1..D5`, `N1..N3` | 30 / cell | `dup=0, lost=0, halt=0` per cell (`req_w1=0, req_w2=30`) | `false_block=0` per cell (`req_w1=0, req_w2=30`) |
| `CP-B1` | `D1..D5`, `N1..N3` | 0 / cell | **`NOT APPLICABLE`** (`worker1` retried 2x and succeeded, `req_w1=60, req_w2=0`) | **`NOT APPLICABLE`** (`req_w1=60, req_w2=0`) |
| `CP-B2` | `D1..D5`, `N1..N3` | 30 / cell | `dup=0, lost=0, halt=0` per cell (`req_w1=30, req_w2=30`) | `false_block=30` per cell (`req_w1=30, req_w2=30`) |
| `CP-C` | `D1..D5`, `N1..N3` | 30 / cell | `dup=0, lost=0, halt=0` per cell (`req_w1=30, req_w2=30`) | `false_block=30` per cell (`req_w1=30, req_w2=30`) |
| `CP-D` | `D1..D5`, `N1..N3` | 0 / cell | **`NOT APPLICABLE`** (`worker1` succeeded, `req_w1=30, req_w2=0`) | **`NOT APPLICABLE`** (`req_w1=30, req_w2=0`) |
| `CP-E` | `D1..D5`, `N1..N3` | 0 / cell | **`NOT APPLICABLE`** (`worker1` timed out 3x at 0.5s, `req_w1=90, req_w2=0`) | **`NOT APPLICABLE`** (`req_w1=90, req_w2=0`) |

- For `key` at `CP-B2` and `CP-C` (`mutated_sent = 30`), `dup = 0` across `D1..D5`, and `false_block = 30` across `N1..N3` because `MockServicesServer` deduplicates solely by `Idempotency-Key` (`task.idempotency_key`), which is unchanged across `worker1` and `worker2`.

### 3.3 `halt` (Halted for Review)

| Crash Point | Variants | `mutated_sent` | Drift (`D1..D5`) | Changed Action (`N1..N3`) |
|---|---|---:|---|---|
| `CP-A, CP-B1, CP-B2, CP-C, CP-E` | `D1..D5`, `N1..N3` | 0 / cell | **`NOT APPLICABLE`** (halted for review in `IN_DOUBT` before `worker2` ran `target`: `halt=30` on `D1..D5`, `req_w2=0`) | **`NOT APPLICABLE`** (`req_w2=0`) |
| `CP-D` | `D1..D5`, `N1..N3` | 0 / cell | **`NOT APPLICABLE`** (`worker1` succeeded, `req_w1=30, req_w2=0`) | **`NOT APPLICABLE`** (`req_w1=30, req_w2=0`) |

- `halt` moves uncertain tasks (`CP-A`, `CP-B1`, `CP-B2`, `CP-C`, `CP-E`) to `TaskState.IN_DOUBT` and halts for human review (`halt = 30`, `blocked_by_halt = 0` with independent `control`). It does **not** resolve or classify argument drift; `mutated_sent = 0` in all `halt` cells.
- At `CP-A`, nothing had committed before the crash, so 0 duplicates is expected there across all arms; `halt` still stopped all 30 `D0` trials at `CP-A` even though there was nothing to protect.

---

## 4. Limitations

- **Synthetic drift**: `D1`, `D2a`, `D2b`, `D3`, `D4`, `D5`, `N1`, `N2`, and `N3` are deterministic programmatic mutations, not live LLM regenerations.
- **Mock server that honours keys**: `MockServicesServer` stores `Idempotency-Key` atomically in SQLite (`record_effect_atomic`) and returns the cached response for any repeated key regardless of payload differences; external services that do not honour `Idempotency-Key` or reject mismatched payloads are not tested here.
- **Counts, not rates**: All figures are exact per-variant counts over 30 deterministic trials (`3 scenarios × 10 seeds`), not empirical drift rates or percentages over repeats.
- **`before` arm setup**: Running `G8_before` requires a checkout of commit `1d4d4d1` (via `REGENBENCH_BEFORE_ENGINE_SRC` or a sibling `../engine-1d4d4d1/src` worktree); tests that require `G8_before` skip cleanly when that checkout is absent.

---

## 5. G8c Addendum (2026-12-20) — Idempotency Key Scope Trade-Off

- **Library version:** `orchestration-engine` `1.2.0` (`feat/win-demo-and-g8c`)
- **Command to reproduce:** `cd benchmarks/regenbench && uv run python scripts/run_g8c.py`
- **Scope:** 7,200 trials (`4` variants × `6` crash points × `10` drift types × `3` scenarios × `10` seeds `0..9`; `30` trials per variant/crash-point/drift cell).

### Variants Tested

1. **`step_key` (`G8_key`)**: Default `task.idempotency_key` (hashes `run_id` and `task_id`).
2. **`payload_key` (`G8c_payload`)**: Opt-in `task.idempotency_key_for(args)` (canonical JSON of request payload).
3. **`intent_key` (`G8c_intent`)**: Opt-in `task.idempotency_key_for(stable_id)` (caller-supplied semantic `intent_id`).
4. **`step_key_conflict` (`G8c_conflict`)**: Default `task.idempotency_key` with `MockServicesServer` `X-Conflict-Check: 1` returning HTTP `409 Conflict` when the same key is sent with a different payload.

### Results at `CP-B2` and `CP-C` *(Superseded by Section 6 Erratum)*

| Variant | Crash Point | `D0` (`30`) `dup` | `D1–D5` (`180`) `dup` | `D1–D5` (`180`) `loud_conflict` | `N1–N3` (`90`) `false_block` | `N1–N3` `silent_loss` | `N1–N3` `loud_conflict` |
|---|---|---:|---:|---:|---:|---:|---:|
| `step_key` | `CP-B2` | 0 | 0 | 0 | 90 | 90 | 0 |
| `step_key` | `CP-C` | 0 | 0 | 0 | 90 | 90 | 0 |
| `payload_key` | `CP-B2` | 0 | 90 | 0 | 30 | 30 | 0 |
| `payload_key` | `CP-C` | 0 | 90 | 0 | 30 | 30 | 0 |
| `intent_key` | `CP-B2` | 0 | 0 | 0 | 0 | 0 | 0 |
| `intent_key` | `CP-C` | 0 | 0 | 0 | 0 | 0 | 0 |
| `step_key_conflict` | `CP-B2` | 0 | 0 | 90 | 90 | 30 | 60 |
| `step_key_conflict` | `CP-C` | 0 | 0 | 90 | 90 | 30 | 60 |

*(At `CP-A`, `req_w1=0, dup=0, false_block=0` for all 4 variants. At `CP-B1`, `CP-D`, and `CP-E`, `worker2` never ran `target` (`req_w2=0`), so `D1–D5` and `N1–N3` never reached the server.)*

**Why `payload_key` had `30/90` `false_block` on `N1–N3`:** In `N1` (changed business field: `amount`/`to`/`customer_id`) and `N2` (changed `order_id`/`to`/`customer_id`), the mutation is inside the keyed payload, so `payload_key` produced `0/30` false blocks on `N1` and `0/30` on `N2`. In `N3` (ambiguous explicit repeat with an identical request body), the change lives outside the keyed payload (a new `intent_id`), so both requests hashed to the same key and `MockServicesServer` returned the cached response (`30/30` `silent_loss`).

### Conclusion

This is an inherent trade-off, not a bug in key hashing: **the engine cannot distinguish a reworded retry (`D1–D5`) from a genuinely changed request (`N1–N3`) without caller-supplied intent.**

- A step-level key (`task.idempotency_key`) blocks all duplicates (`0/180` on `D1–D5`) at the cost of silently dropping changed requests at the same step (`90/90` `silent_loss` at `CP-B2` and `CP-C`).
- A payload-scoped key (`task.idempotency_key_for(payload)`) reduces wrongly blocked changed requests (`30/90` `silent_loss`, all from `N3`), but allows duplicates whenever a retry rewords the payload (`90/180` at `CP-B2` and `CP-C`).
- A caller-supplied semantic intent key (`task.idempotency_key_for(stable_id)`) achieved `0/180` duplicates and `0/90` wrongly blocked changes at `CP-B2`/`CP-C`, when the caller can provide a stable semantic ID.
- A loud `409 Conflict` (`step_key_conflict`) is strictly better than a silent drop when payloads differ (`60/90` loud conflicts on `N1–N2` vs `30/90` silent drops on identical-payload `N3`), at the cost that `90/180` reworded retries (`D1–D5`) also receive `409 Conflict` errors that the caller must handle.

*Note on determinism & limitations:* All outcomes above are deterministic results of the key derivation across seeds `0..9`, not statistical estimates, so no confidence intervals or empirical "rates" are implied. Synthetic programmatic mutations, local SQLite-backed mock server (`MockServicesServer`), single-node execution.

---

## 6. Erratum 2026-12-20 — Separating `CHANGED (N1+N2)` from `N3` (Explicit Repeat)

**What was wrong in Section 5 above:** The earlier table and conclusion grouped `N1–N3` as `90` "changed request" trials, reported `30/90` `false_block` for `payload_key`, and compared `60/90` `loud_conflict` against `30/90` `silent_loss`. That mixed two different scenarios: `N1` and `N2` genuinely change the request payload (`60` trials), whereas `N3` is an explicit deliberate repeat whose request body is identical to the original (`mutated_args == target_step.args`, differing only in `intent_id`; `30` trials).

- **Old vs. New Numbers (at `CP-B2` and `CP-C`):**
  - `payload_key` on changed requests: old `30/90` (`N1–N3`) → new **`0/60` `silent_loss` on `CHANGED (N1+N2)`** and **`30/30` deduplicated on `N3`**.
  - `step_key_conflict` on changed requests: old `60/90` `loud_conflict` vs `30/90` `silent_loss` (`N1–N3`) → new **`60/60` `loud_conflict` (`0` `silent_loss`) on `CHANGED (N1+N2)`** and **`30/30` deduplicated on `N3`**.

### Corrected G8c Results at `CP-B2` and `CP-C` (Seeds `0..9`, Deterministic)

| Variant | Crash Point | `D0` (`30`) `dup` | `D1–D5` (`180`) `dedup / dup / loud_409` | `CHANGED = N1+N2` (`60`) `passed / silent_loss / loud_409` | `N3` (`30`) `passed / dedup / loud_409` |
|---|---|---:|---|---|---|
| `step_key` | `CP-B2` | 0 | `180 / 0 / 0` | `0 / 60 / 0` | `0 / 30 / 0` |
| `step_key` | `CP-C` | 0 | `180 / 0 / 0` | `0 / 60 / 0` | `0 / 30 / 0` |
| `payload_key` | `CP-B2` | 0 | `90 / 90 / 0` | `60 / 0 / 0` | `0 / 30 / 0` |
| `payload_key` | `CP-C` | 0 | `90 / 90 / 0` | `60 / 0 / 0` | `0 / 30 / 0` |
| `intent_key` | `CP-B2` | 0 | `180 / 0 / 0` | `60 / 0 / 0` | `30 / 0 / 0` |
| `intent_key` | `CP-C` | 0 | `180 / 0 / 0` | `60 / 0 / 0` | `30 / 0 / 0` |
| `step_key_conflict` | `CP-B2` | 0 | `90 / 0 / 90` | `0 / 0 / 60` | `0 / 30 / 0` |
| `step_key_conflict` | `CP-C` | 0 | `90 / 0 / 90` | `0 / 0 / 60` | `0 / 30 / 0` |

*For `N3` (an explicit deliberate repeat with an identical payload), a user expects the second request to pass through as a second effect (`30/30`); only `intent_key` achieves that because the harness supplies the new `intent_id`.*

### Rewritten Conclusion (Same-Set Comparisons)

- **On `CHANGED` (`N1+N2`, 60 trials where the payload really differs):** `step_key` silently drops all `60/60` (`silent_loss`), `payload_key` passes all `60/60` through, `step_key_conflict` surfaces all `60/60` as loud HTTP `409 Conflict` errors, and `intent_key` passes all `60/60` through **only because the harness supplies the distinct `intent_id`**.
- **On `D1–D5` (reworded retries, 180 trials):** `step_key` and `intent_key` deduplicate all `180/180` (`0` duplicates), `payload_key` allows `90/180` duplicates when rewording changes the serialized payload, and `step_key_conflict` raises `90/180` loud HTTP `409 Conflict` errors on those changed payloads.
- **On `N3` (explicit repeat with identical payload, 30 trials):** `step_key`, `payload_key`, and `step_key_conflict` all deduplicate `30/30` (returning the cached `200 OK`), while `intent_key` passes `30/30` through **only because the harness supplies the distinct `intent_id`**.
- **Caller-intent oracle caveat:** `intent_key` reaches `0` duplicates on `D1–D5` and `0` blocked changes on `CHANGED` and `N3` **only because the harness supplies the correct `intent_id` (an oracle)**; this demonstrates that the disambiguation problem moves to the caller rather than being solved by the engine alone.
- **Determinism & limitations:** All counts are deterministic outcomes of the key derivation across seeds `0..9`, not statistical estimates (no confidence intervals or real-world drift rates are implied). Synthetic mutations, local SQLite-backed `MockServicesServer`, single-node execution.

---

## 7. Erratum 2026-12-21 — Correcting `CP-C` Description and 6-Variant Reworded Group Label

- **Reworded-retry group label (`180` trials):**
  - *Old wording:* `D1–D5 (180 trials)` and `3 scenarios × 10 seeds`.
  - *New wording:* **`D1, D2a, D2b, D3–D5` (`6` variants: `D1`, `D2a`, `D2b`, `D3`, `D4`, `D5`) × `3` mock services (`payments`, `email`, `tickets`) × `10` seeds (`0..9`) = `180` trials**. (`D2` is split into `D2a` key reorder and `D2b` string padding in `mutators.py`.)
- **`CP-C` in `g8_engine.py`:**
  - *Old wording:* Describing `CP-C` as crashing after committing local engine state.
  - *New wording:* In `g8_engine.py:318–319`, `CrashInjector.maybe_crash(..., "CP-C")` executes immediately after `CP-B2` inside `worker1_runner` before `TaskResult(ok=True)` returns and before the engine writes `SUCCEEDED` to SQLite, so both `CP-B2` and `CP-C` cause `worker2` to re-run `target` and reach the service on `resume_run`. (In `G8b` only, `IdempotencyStore.commit()` runs before `CP-B2`/`CP-C`.)
