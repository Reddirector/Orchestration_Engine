# Retry Safety Under Crashes and Timeouts

## 1. Problem

When a workflow task commits an external side effect—such as charging a payment card or sending an email—and then crashes or times out before acknowledging completion, the coordinator cannot tell whether the effect happened. Automatic retries or `resume_run` re-execute the interrupted step under at-least-once semantics, which can repeat the side effect.

## 2. Setup

We evaluated four idempotency-key derivations in `benchmarks/regenbench` against a local SQLite-backed mock service (`MockServicesServer`) that honours `Idempotency-Key` headers. Counts below cover crash points `CP-B2` (worker dies after the service commits and responds, before returning `TaskResult`) and `CP-C` (in `g8_engine.py`, placed immediately after `CP-B2` inside `worker1_runner` before `SUCCEEDED` is committed to SQLite), where a second attempt reaches the service. Each drift group ran across `3` mock services (`payments`, `email`, `tickets`) × `10` seeds (`0..9`):

- `D0` (identical retry, 1 variant): `30` trials
- `D1, D2a, D2b, D3–D5` (reworded retry of the same intent, 6 variants): `180` trials
- `CHANGED` (`N1+N2`, payload differs, 2 variants): `60` trials
- `N3` (deliberate repeat with identical payload and a different `intent_id` label, 1 variant): `30` trials

## 3. Results (`CP-B2` and `CP-C`)

| Key Derivation | `D0` (`30`) `dup` | `D1, D2a, D2b, D3–D5` (`180`) `dedup / dup / 409` | `CHANGED = N1+N2` (`60`) `passed / silent_loss / 409` | `N3` (`30`) `passed / dedup / 409` |
|---|---:|---|---|---|
| `step_key` (`task.idempotency_key`) | 0 | `180 / 0 / 0` | `0 / 60 / 0` | `0 / 30 / 0` |
| `payload_key` (`idempotency_key_for(payload)`) | 0 | `90 / 90 / 0` | `60 / 0 / 0` | `0 / 30 / 0` |
| `step_key_conflict` (`step_key` + `409` check) | 0 | `90 / 0 / 90` | `0 / 0 / 60` | `0 / 30 / 0` |
| `intent_key` (`idempotency_key_for(stable_id)`) | 0 | `180 / 0 / 0` | `60 / 0 / 0` | `30 / 0 / 0` |

## 4. Finding

Within the benchmark's definitions, an identical retry (`D0`) and a deliberate identical repeat (`N3`) send the exact same request on the wire and differ only in the caller's `intent_id` label. As a logical consequence, any key computed solely from the step and the request payload cannot both deduplicate `D0` and allow `N3`. The `intent_key` row reaches zero duplicates and zero blocked changes only because the harness supplies the correct `intent_id` (an oracle); this moves disambiguation to the caller rather than solving it inside the engine.

## 5. Practical Guidance

For `CHANGED` payloads, a loud conflict (`step_key_conflict`, HTTP `409`) surfaces payload mismatches instead of silently returning a stale cached response (`60` loud `409` errors vs `60` silent drops), at the cost that `90` of `180` reworded retries (`D1, D2a, D2b, D3–D5`) also receive `409` errors that the caller must handle. `orchestration-engine` keeps `task.idempotency_key` unchanged by default and provides two opt-in mechanisms: `Task.idempotency_key_for(intent)` to scope keys by payload or caller-supplied semantic intent, and `on_uncertain="halt"` to move timed-out, crashed, or exception-interrupted tasks to `TaskState.IN_DOUBT` for review via `resolve_in_doubt`.

## 6. Limitations

This evaluation uses a synthetic mock service on one machine under one fault model (process kill). The engine is not tested across physical nodes, network partitions, or HPC scale, and counts are deterministic across seeds `0..9`, not statistical estimates. The crash-recovery demo (`examples/crash_recovery_demo.py`) shows completed tasks (`extract`, `1` execution) are not re-executed after a coordinator kill, while the interrupted task (`transform`, `2` executions) re-executes—the same at-least-once behavior addressed here.

## 7. Reproduce

- **Library version:** `orchestration-engine` `1.2.1`
- **G8c benchmark:** `cd benchmarks/regenbench && uv run python scripts/run_g8c.py` (measured once on Windows 11 / i7-13700HX / Python 3.12.16: 7,200 trials in `1609.4 s`, ~27 min; 3,600-trial gate in `710.4 s`)
- **Crash-recovery demo:** `uv run python examples/crash_recovery_demo.py`
- **References:** [G8 Results & Erratum](https://github.com/Reddirector/Orchestration_Engine/blob/main/benchmarks/regenbench/docs/G8_RESULTS.md) · [ADR 015](../decisions/015-idempotency-key-scope.md)
