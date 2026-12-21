# ADR 015: Idempotency Key Scope (`task.idempotency_key` vs `task.idempotency_key_for`)

## Status
Accepted (v1.2.0)

## Context
`task.idempotency_key` hashes `(run_id, task_id)` so a task step emits the same key across retries and `resume_run`. In the G8 benchmark (`benchmarks/regenbench/docs/G8_RESULTS.md`), forwarding `task.idempotency_key` prevented duplicate side effects on identical and reworded retries (`0/180` duplicates on `D1, D2a, D2b, D3–D5` at `CP-B2` and `CP-C`), but also caused the mock server to silently drop genuinely changed payloads (`60/60` `silent_loss` on `CHANGED = N1+N2`) and explicit identical-payload repeats (`30/30` on `N3`).

## Options Considered (at `CP-B2` & `CP-C`, Deterministic Across Seeds `0..9`)

| Option | `D1, D2a, D2b, D3–D5` (`180`) Reworded Retry | `CHANGED = N1+N2` (`60`) Changed Payload | `N3` (`30`) Explicit Repeat | Notes |
|---|---|---|---|---|
| **A. Step-level key** (`task.idempotency_key`) | `180` dedup, `0` dup | `0` passed, `60` `silent_loss` | `0` passed, `30` dedup | Default behavior |
| **B. Payload-scoped key** (`idempotency_key_for(payload)`) | `90` dedup, `90` dup | `60` passed, `0` `silent_loss` | `0` passed, `30` dedup | Opt-in per call |
| **C. Semantic-intent key** (`idempotency_key_for(stable_id)`) | `180` dedup, `0` dup | `60` passed, `0` `silent_loss` | `30` passed, `0` dedup | Requires caller intent oracle |
| **D. Step key + server `409` check** | `90` dedup, `90` `loud_409` | `0` passed, `60` `loud_409` | `0` passed, `30` dedup | Depends on downstream server |

*(Counts from `benchmarks/regenbench/docs/G8_RESULTS.md` Section 6 Erratum; synthetic mock-server benchmark, not real-world drift rates.)*

## Decision
Keep `task.idempotency_key` **byte-for-byte unchanged** as the default step-level key, and add an opt-in helper `Task.idempotency_key_for(intent: Any) -> str` that hashes `self.idempotency_key` with canonical JSON (`sort_keys=True`, compact separators) of `intent`.

The engine cannot distinguish a reworded retry from a genuinely changed request on its own; `intent_key` achieves `0` duplicates and `0` blocked changes in G8c only because the harness supplies the correct `intent_id` (an oracle), moving the disambiguation responsibility to the caller.
