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
