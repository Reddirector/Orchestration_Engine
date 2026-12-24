# ADR 016: Timeout Side Effects, Process-Tree Termination, and Supervisor Halt Safety

- **Status:** Accepted
- **Date:** 2026-12-21
- **Context:** Stage 8 characterization (`benchmarks/timeout_effects/run_timeout_matrix.py`)

## Context

When a workflow task times out, the coordinator cannot know whether the task's external side effect already committed, is still in flight, or will land later. Stage 8 characterized eight hypotheses (`H1`–`H8`) across `executor="thread"` and `executor="process"` on Windows 11 (Intel i7-13700HX, Python 3.12.16):

| Hypothesis | Verdict | Evidence |
|---|---|---|
| `H1` Late effect after retry | **CONFIRMED** | Unkeyed `thread` (`max_concurrency=2`) recorded `["attempt2_retry", "attempt1_late"]` (`2` effects). Keyed recorded `["attempt2_retry"]` (`1` effect). |
| `H2` Interpreter exit hang | **CONFIRMED** | `run_workflow` returned in `0.125s`, process exited at `2.297s` (`2.172s` hang joining non-daemon pool thread). |
| `H3` Real concurrency exceeds `max_concurrency` | **REFUTED** | `ThreadPoolExecutor` capped active threads at `1` (`max_concurrency=1`), though the coordinator immediately frees the `in_flight` slot (`runner.py:594`) and starts the next queued task's deadline timer early. |
| `H4` Thread accumulation on repeated timeouts | **CONFIRMED** | 4 consecutive timed-out `run_workflow` calls grew `threading.active_count()` from `1` to `5` (`+4`) until blocked threads released. |
| `H5` Late return mutates state/DB/hooks | **REFUTED** | Late `TaskResult(ok=True)` left `task.state`, `task_events` (`6`), `task_outputs`, and `hooks` unchanged. |
| `H6` Grandchild process orphan on timeout | **CONFIRMED** | On `win32`, `proc.terminate()`/`proc.kill()` left spawned grandchild PID `12408` alive after worker timeout. |
| `H7` Slow-but-successful effect repeats up to `max_attempts` | **CONFIRMED** | Unkeyed `thread` and `process` both recorded `3` effects for `3` attempts; keyed recorded `1` effect. |
| `H8` `on_uncertain="halt"`, `timeout_seconds=None`, and `WorkflowSupervisor` | **CONFIRMED** | `on_uncertain="halt"` reached `in_doubt` on both executors and resumed via `resolve_in_doubt(..., "retry")`. `timeout_seconds=None` completed normally. **Defect found:** `WorkflowSupervisor.scan_and_heal` reset a stuck `on_uncertain="halt"` task directly to `ready` (`RETRY`), bypassing `IN_DOUBT`. |

## Options Evaluated

| Option | Addresses | Trade-off |
|---|---|---|
| (a) Documentation + recommend `executor="process"` | H1, H2, H4 | Zero risk, no runtime change; leaves H6 and supervisor H8 defect unfixed. |
| (b) Opt-in cooperative cancellation token | H1, H4, H7 | Requires new public API and runner signature changes; feature growth is frozen. |
| (c) Opt-in per-attempt fencing token | H1 (stale overwrite ordering) | Requires new public API and service-side fencing support; does not stop H6/H8. |
| (d) Run `executor="thread"` on daemon threads | H2 | Changes default shutdown behavior (abruptly kills in-flight threads at exit); rejected for default behavior. |
| (e) Keep concurrency slot occupied until abandoned thread exits | H3 timeout-while-queued | Re-introduces blocking on hung threads (reverts ADR 001). |
| (f) **Targeted bug fixes only** (process-tree kill on timeout for H6; supervisor respects `on_uncertain="halt"` for H8) + document H1/H2/H3/H4/H7 | H6, H8 defect | Smallest diff, zero new public API, preserves all invariants and default behavior for `on_uncertain="retry"`. |

## Decision

Adopt **Option (f)**:

1. **H6 fix (`src/orchestration_engine/runner.py`):** When terminating a timed-out worker in `_run_coordinator_process`, terminate the worker's process tree (`taskkill /F /T /PID` on Windows; `/proc` descendant walk + `SIGTERM`/`SIGKILL` on POSIX so the worker stays in the engine's process group for `os.killpg` crash handling) with fallback to `proc.terminate()` / `proc.kill()`.
2. **H8 supervisor fix (`src/orchestration_engine/supervisor.py`):** In `WorkflowSupervisor.scan_and_heal`, inspect `definition_json` for the task's `on_uncertain` policy. When `on_uncertain == "halt"` and the configured remedy is `AutoRemedy.RETRY`, transition the task to `in_doubt` (and mark `runs.status = 'failed'`) instead of resetting it to `ready`.
3. **No new public API and no default behavior change** for `executor="thread"` (daemon threads rejected; ADR 001 preserved). H1, H2, H3 queue-timer note, H4, and H7 are documented in `docs/limitations.md` and `docs/retry-safety.md`.

## Consequences

- Timed-out `executor="process"` workers no longer orphan spawned grandchild processes on Windows or POSIX.
- `WorkflowSupervisor` no longer bypasses `on_uncertain="halt"` by auto-retrying uncertain stuck tasks.
- Thread-backend trade-offs (H1, H2, H3 queue-timer behavior, H4) remain explicitly documented; users requiring hard termination should use `executor="process"`, and users requiring no blind retries should set `on_uncertain="halt"` and/or forward `task.idempotency_key`.
- All 159 `__all__` exports and existing G8 behavior remain unchanged.
