# Retry Safety (G8)

When a task commits an external side effect (such as an HTTP API call or database write) and then crashes or times out before reporting completion, automatic retries or `resume_run` can repeat that side effect.

`orchestration-engine` provides two complementary primitives in `v1.0.0`:

1. **`task.idempotency_key`**: A read-only deterministic key derived from `(run_id, task_id)` that remains identical across retries, `resume_run`, and keyed subworkflows (`execute_subworkflow(..., subworkflow_key=...)`).
2. **`on_uncertain="halt"`**: Moves a task to `TaskState.IN_DOUBT` on timeout, worker death, unhandled exception, or `RUNNING` state found during `resume_run`, halting automatic retries until resolved via `resolve_in_doubt(conn, run_id, task_id, decision, ...)`.

## Synthetic Benchmark Summary

In a synthetic benchmark with a mock service that honours idempotency keys (`MockServicesServer`, 30 trials per variant, 5,400 total trials):

- **Baseline (`v1.0.0` at `1d4d4d1`, `RetryPolicy(max_attempts=3)`)**: Duplicated the effect (`dup = 30/30`) on `D0` at crash points `CP-B1`, `CP-B2`, `CP-C`, and `CP-E`.
- **Forwarding `task.idempotency_key`**: Prevented duplicates (`dup = 0/30`) across `D0` and reworded retries (`D1, D2a, D2b, D3–D5`), but also blocked genuinely changed payloads (`60/60` on `CHANGED = N1+N2`) and explicit identical-payload repeats (`30/30` on `N3`) at `CP-B2` and `CP-C` where the request reached the server because the mock server deduplicated solely by `Idempotency-Key`. See the G8c Erratum in [G8_RESULTS.md](https://github.com/Reddirector/Orchestration_Engine/blob/main/benchmarks/regenbench/docs/G8_RESULTS.md) for `task.idempotency_key_for(intent)` trade-offs.
- **`on_uncertain="halt"`**: Avoided duplicates by moving uncertain tasks to `TaskState.IN_DOUBT` and stopping for human review (`halt = 30/30` at `CP-A`, `CP-B1`, `CP-B2`, `CP-C`, `CP-E`, including `D0` at `CP-A` where nothing had committed yet).

These are synthetic benchmark counts, not real-world drift rates.

For the full 5,400-trial matrix, crash-point definitions, and limitations, see [G8_RESULTS.md](https://github.com/Reddirector/Orchestration_Engine/blob/main/benchmarks/regenbench/docs/G8_RESULTS.md).
