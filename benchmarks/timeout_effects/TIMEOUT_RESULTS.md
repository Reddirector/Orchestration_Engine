# Stage 8 Timeout Side-Effects Results

- **Environment:** Windows 11, Intel i7-13700HX (24 logical cores), Python 3.12.16
- **Script:** `uv run python benchmarks/timeout_effects/run_timeout_matrix.py`
- **Total matrix trials:** `48` (`2` executors × `2` key modes × `2` `on_uncertain` modes × `2` latency modes × `3` trials per cell)
- **Settings:** `RetryPolicy(max_attempts=3, delay_seconds=0.0)`. `thread` uses `timeout_seconds=0.12s`, `sleep_s=0.35s` (`max_concurrency=3` on `late_over_timeout` so retries do not queue behind attempt 1); `process` uses `timeout_seconds=1.2s`, `sleep_s=2.2s` (`max_concurrency=1`) so Windows `spawn` completes before timing out.

## 1. Matrix Results (Identical Before & After; Only H6 & Supervisor H8 Changed)

| Executor | `honour_keys` | `on_uncertain` | `latency_mode` | Trials | `effects_total` | `effects/trial` | `final_state` | `attempts/trial` | `peak_concurrency` |
|---|---|---|---|---:|---:|---:|---|---:|---:|
| `thread` | `false` | `retry` | `fast_under_timeout` | 3 | 3 | 1 | `succeeded` | 1 | 1 |
| `thread` | `false` | `retry` | `late_over_timeout` | 3 | 9 | 3 | `failed` | 3 | 3 |
| `thread` | `false` | `halt` | `fast_under_timeout` | 3 | 3 | 1 | `succeeded` | 1 | 1 |
| `thread` | `false` | `halt` | `late_over_timeout` | 3 | 3 | 1 | `in_doubt` | 1 | 1 |
| `thread` | `true` | `retry` | `fast_under_timeout` | 3 | 3 | 1 | `succeeded` | 1 | 1 |
| `thread` | `true` | `retry` | `late_over_timeout` | 3 | 3 | 1 | `failed` | 3 | 3 |
| `thread` | `true` | `halt` | `fast_under_timeout` | 3 | 3 | 1 | `succeeded` | 1 | 1 |
| `thread` | `true` | `halt` | `late_over_timeout` | 3 | 3 | 1 | `in_doubt` | 1 | 1 |
| `process` | `false` | `retry` | `fast_under_timeout` | 3 | 3 | 1 | `succeeded` | 1 | 1 |
| `process` | `false` | `retry` | `late_over_timeout` | 3 | 9 | 3 | `failed` | 3 | 1 |
| `process` | `false` | `halt` | `fast_under_timeout` | 3 | 3 | 1 | `succeeded` | 1 | 1 |
| `process` | `false` | `halt` | `late_over_timeout` | 3 | 3 | 1 | `in_doubt` | 1 | 1 |
| `process` | `true` | `retry` | `fast_under_timeout` | 3 | 3 | 1 | `succeeded` | 1 | 1 |
| `process` | `true` | `retry` | `late_over_timeout` | 3 | 3 | 1 | `failed` | 3 | 1 |
| `process` | `true` | `halt` | `fast_under_timeout` | 3 | 3 | 1 | `succeeded` | 1 | 1 |
| `process` | `true` | `halt` | `late_over_timeout` | 3 | 3 | 1 | `in_doubt` | 1 | 1 |

*Total trials verified:* `16 × 3 = 48`.

## 2. Targeted Hypothesis Probes (`H1`–`H8`, Before vs. After Fixes)

| Hypothesis | Before Verdict | Before Evidence | After Fix Status |
|---|---|---|---|
| `H1` Late effect | `CONFIRMED` | Unkeyed `["attempt2_retry", "attempt1_late"]` (`2` effects); keyed `["attempt2_retry"]` (`1` effect) | Unchanged (inherent to non-preemptable threads; mitigate with `idempotency_key` / `on_uncertain="halt"`) |
| `H2` Exit hang | `CONFIRMED` | `run_returned_s=0.125`, `process_exit_s=2.297`, `exit_hang_s=2.172` | Unchanged (documented; changing to daemon threads rejected for default behavior) |
| `H3` Concurrency accounting | `REFUTED` | `peak_active=1` (`max_concurrency=1`); coordinator frees slot immediately and starts next queued task's deadline early | Unchanged (documented in `docs/limitations.md`) |
| `H4` Thread accumulation | `CONFIRMED` | `threads_before=1`, `threads_after_4_timeouts=5` (`+4` while blocked), `threads_after_release=1` | Unchanged (documented in `docs/limitations.md`) |
| `H5` Late return mutation | `REFUTED` | `state`, `task_events` (`6`), `task_outputs`, and `hooks` unchanged after late return | Still `REFUTED` |
| `H6` Process grandchild orphan | `CONFIRMED` | Grandchild PID `12408` survived worker timeout kill on `win32` | **FIXED** (`_terminate_process_tree` in `runner.py`; verified by `tests/test_timeout_characterization.py::test_h6_process_timeout_kills_grandchild`) |
| `H7` Retry budget repeats slow effect | `CONFIRMED` | Unkeyed `thread` and `process` both recorded `3` effects for `3` attempts | Unchanged (at-least-once semantics; mitigate with `idempotency_key` / `on_uncertain="halt"`) |
| `H8` `on_uncertain="halt"` & `WorkflowSupervisor` | `CONFIRMED` | Both executors hit `in_doubt` and resumed to `succeeded`; `timeout_seconds=None` succeeded; **supervisor defect:** reset `on_uncertain="halt"` task to `ready` (`RETRY`) | **FIXED** (`WorkflowSupervisor.scan_and_heal` transitions `on_uncertain="halt"` tasks to `in_doubt` with `remedy_applied="NOTIFY"`, marking `runs.status="failed"`) |

## 3. Scope Note

All measurements above were executed on a single Windows 11 laptop with synthetic local SQLite effects. Linux CI validates POSIX `os.setpgrp()` / `os.killpg` process-group termination on Python 3.12 and 3.13.
