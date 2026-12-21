# Retry Safety Under Crashes and Timeouts

## 1. Problem

When a workflow task commits an external side effect—such as charging a payment card or sending an email—and then crashes or times out before acknowledging completion, the coordinator cannot tell whether the effect happened. Automatic retries or `resume_run` re-execute the interrupted step under at-least-once semantics, which can repeat the side effect.

## 2. Setup

We evaluated four idempotency-key derivations in a synthetic benchmark (`benchmarks/regenbench`) against a local SQLite-backed mock service (`MockServicesServer`) that honours `Idempotency-Key` headers. Results below cover crash points `CP-B2` (worker crashes after the service commits and responds) and `CP-C` (worker crashes after committing local state), where a second attempt reaches the service. Each scenario ran deterministically across `3` scenarios × `10` seeds (`0..9`), yielding exact counts rather than real-world drift rates:

- `D0` (identical retry): `30` trials
- `D1–D5` (reworded retry of the same intent): `180` trials
- `CHANGED` (`N1+N2`, payload really differs): `60` trials
- `N3` (deliberate repeat with identical payload and a different `intent_id` label): `30` trials

## 3. Results (`CP-B2` and `CP-C`)

| Key Derivation | `D0` (`30`) `dup` | `D1–D5` (`180`) `dedup / dup / 409` | `CHANGED = N1+N2` (`60`) `passed / silent_loss / 409` | `N3` (`30`) `passed / dedup / 409` |
|---|---:|---|---|---|
| `step_key` (`task.idempotency_key`) | 0 | `180 / 0 / 0` | `0 / 60 / 0` | `0 / 30 / 0` |
| `payload_key` (`idempotency_key_for(payload)`) | 0 | `90 / 90 / 0` | `60 / 0 / 0` | `0 / 30 / 0` |
| `step_key_conflict` (`step_key` + `409` check) | 0 | `90 / 0 / 90` | `0 / 0 / 60` | `0 / 30 / 0` |
| `intent_key` (`idempotency_key_for(stable_id)`) | 0 | `180 / 0 / 0` | `60 / 0 / 0` | `30 / 0 / 0` |

## 4. Finding

Within the benchmark's definitions, an identical retry (`D0`) and a deliberate identical repeat (`N3`) send the exact same request on the wire and differ only in the caller's `intent_id` label. As a logical consequence, any key computed solely from the step and the request payload cannot both deduplicate `D0` and allow `N3`. The `intent_key` row reaches zero duplicates and zero blocked changes only because the benchmark harness supplies the correct `intent_id` (an oracle); this moves the disambiguation responsibility to the caller rather than solving it inside the engine.

## 5. Practical Guidance

For changed payloads (`CHANGED`), a loud conflict (`step_key_conflict`, HTTP `409`) is a better failure mode than silently returning a stale cached response (`60` loud `409` errors vs `60` silent drops), at the cost that `90` of `180` reworded retries (`D1–D5`) also receive `409` errors that the caller must handle. `orchestration-engine` keeps the step-level `task.idempotency_key` unchanged by default and provides two opt-in mechanisms: `Task.idempotency_key_for(intent)` to scope keys by payload or caller-supplied semantic intent, and `on_uncertain="halt"` to move timed-out, crashed, or exception-interrupted tasks to `TaskState.IN_DOUBT` for human review via `resolve_in_doubt`.

## 6. Limitations

This evaluation uses a synthetic mock service on a single machine under one fault model (process kill). The engine is not tested across physical nodes, real network partitions, or at HPC scale, and the table reports deterministic outcomes across seeds `0..9`, not statistical estimates. The crash-recovery demo (`examples/crash_recovery_demo.py`) shows that already-completed tasks (`extract`, `1` execution) are not re-executed after a coordinator kill, while the interrupted task (`transform`, `2` executions) is re-executed—the same at-least-once behavior addressed here.

## 7. Reproduce

- **Library version:** `orchestration-engine` `1.2.1`
- **G8c benchmark:** `cd benchmarks/regenbench && uv run python scripts/run_g8c.py`
- **Crash-recovery demo:** `uv run python examples/crash_recovery_demo.py`
- **References:** [G8 Results & Erratum](https://github.com/Reddirector/Orchestration_Engine/blob/main/benchmarks/regenbench/docs/G8_RESULTS.md) · [ADR 015](../decisions/015-idempotency-key-scope.md)
