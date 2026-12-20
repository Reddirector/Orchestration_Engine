# ADR 015: Idempotency Key Scope (`task.idempotency_key` vs `task.idempotency_key_for`)

## Status
Accepted (v1.2.0)

## Context
`task.idempotency_key` hashes `(run_id, task_id)` so a task step emits the same key across retries and `resume_run`. In the G8 benchmark (`benchmarks/regenbench/docs/G8_RESULTS.md`), forwarding `task.idempotency_key` prevented duplicate side effects on identical and reworded retries (`0/180` duplicates on `D1–D5` at `CP-B2` and `CP-C`), but also caused the mock server to block genuinely changed requests at the same step (`90/90` false blocks on `N1–N3` at `CP-B2` and `CP-C`).

## Options Considered

| Option | Reworded Retry (`D1–D5`) | Changed Request (`N1–N3`) | Compatibility |
|---|---|---|---|
| **A. Step-level key only** (`task.idempotency_key`) | `0/180` dup | `90/90` blocked | Existing behavior |
| **B. Payload-scoped key** (`idempotency_key_for(payload)`) | `90/180` dup | `30/90` blocked | Opt-in per call |
| **C. Semantic-intent key** (`idempotency_key_for(stable_id)`) | `0/180` dup | `0/90` blocked | Opt-in; requires caller intent ID |
| **D. Step key + server `409` check** | `0/180` dup (`409` on mismatch) | `90/90` blocked (`409` loud error) | Depends on downstream server |

*(Counts from `benchmarks/regenbench/docs/G8_RESULTS.md` Section 5 at `CP-B2` and `CP-C`; synthetic mock-server benchmark, not real-world drift rates.)*

## Decision
Keep `task.idempotency_key` **byte-for-byte unchanged** as the default step-level key, and add an opt-in helper `Task.idempotency_key_for(intent: Any) -> str` that hashes `self.idempotency_key` with canonical JSON (`sort_keys=True`, compact separators) of `intent`.

The engine cannot distinguish a reworded retry from a genuinely changed request on its own; callers can now choose strict payload scoping (`task.idempotency_key_for(payload)`), semantic intent scoping (`task.idempotency_key_for(stable_id)`), or the default step-level key (`task.idempotency_key`).
