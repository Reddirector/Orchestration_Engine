# Walkthrough: What Happens When a Task Times Out

This guide explains step by step what `orchestration-engine` does when a task runs past `timeout_seconds`, which SQLite rows get written, what `resume_run` does afterwards, and how to answer likely reviewer questions using exact `file:line` references.

## 1. Thread Backend (`executor="thread"`)

1. **Dispatch (`runner.py:461-478`):**
   - The coordinator calls `execute_task(task, conn, current_time)`.
   - `execute_task` increments `task.attempt_count` and writes a `task_events` row: `old_state='ready'`, `new_state='running'`.
   - `on_task_start` hook runs (after persistence).
   - The coordinator computes `mono_deadline = time.monotonic() + task.timeout_seconds` and submits `task_runner(task)` to a `ThreadPoolExecutor(max_workers=max_concurrency)`.
2. **Waiting (`runner.py:510-514`):**
   - The coordinator sleeps in `concurrent.futures.wait(in_flight.keys(), timeout=wait_timeout, return_when=FIRST_COMPLETED)`.
3. **Timeout fires (`runner.py:591-619`):**
   - If `time.monotonic() >= mono_deadline`, the coordinator removes the future from `in_flight` (`del in_flight[fut]`).
   - It calls `_handle_task_failure(..., error=f"timeout after {task.timeout_seconds}s", uncertain=True)`.
   - **SQLite writes (in order):**
     1. `task_outputs`: saves `output_json=NULL` and `error="timeout after ...s"` (`runner.py:161`).
     2. `task_events`:
        - If `on_uncertain="halt"`: writes `old_state='running'`, `new_state='in_doubt'` (`runner.py:162-163`).
        - Otherwise (`on_uncertain="retry"`): calls `fail_task(...)` which writes `old_state='running'`, `new_state='retry_wait'` (if `attempt_count < max_attempts`) or `new_state='failed'`.
   - **Important trade-off:** The timed-out Python thread is **not killed**. It keeps running until it returns or the process exits:
     - Its late return value or exception is ignored by the coordinator (`H5` refuted).
     - Its side effect can still land after a retry's effect (`H1` confirmed).
     - If it is still blocked when the program ends, Python's `atexit` handler waits for the non-daemon pool thread before exiting (`H2` confirmed).
     - The pool still caps real active threads at `max_concurrency`, so the next queued task's `mono_deadline` clock starts while waiting in the pool queue (`H3`).
4. **Cleanup (`runner.py:620-621`):**
   - `pool.shutdown(wait=False, cancel_futures=True)` returns immediately without waiting for stuck threads.

## 2. Process Backend (`executor="process"`)

1. **Dispatch (`runner.py:655-685`):**
   - Same `execute_task` write (`ready -> running`) to `task_events`.
   - Creates a `ctx.Pipe()` and spawns a fresh child OS process via `multiprocessing.get_context("spawn")` running `_process_task_target`.
   - On POSIX, `_process_task_target` calls `os.setpgrp()` so the worker and any child processes it spawns share a dedicated process group.
2. **Timeout fires (`runner.py:779-816`):**
   - Removes the task from `in_flight`, closes `pipe`, and calls `_terminate_process_tree(proc, grace_seconds=0.2)`:
     - **Windows:** runs `taskkill /F /T /PID <proc.pid>` to terminate the worker and all descendants (`H6` fixed), falling back to `proc.terminate()` / `proc.kill()`.
     - **POSIX:** walks `/proc` to collect descendant PIDs and sends `SIGTERM`/`SIGKILL` to descendants and the worker without changing process groups (so `os.killpg(engine_pid, SIGKILL)` still kills both engine and worker on coordinator crash).
   - Calls `_handle_task_failure(..., error=f"timeout after {task.timeout_seconds}s", uncertain=True)`.
   - Same SQLite writes (`task_outputs` then `task_events`) as the thread backend.
3. **Cleanup (`runner.py:817-820`):**
   - Any remaining in-flight workers are closed and terminated via `_terminate_process_tree`.

## 3. What `resume_run` Does Afterwards

1. Reads `runs.status` and `runs.definition_json` (`runner.py:854-868`).
   - If `runs.status` is `'succeeded'` or `'failed'`, returns immediately. (For an `IN_DOUBT` run, an operator must first call `resolve_in_doubt(conn, run_id, task_id, decision)`, which records the decision in `task_events` and re-opens `runs.status = 'running'` for `'succeed'` or `'retry'`.)
2. Replays `task_events` in ascending `id` order to restore each task's latest `state`, `attempt_count`, `next_retry_at`, and `last_error` (`runner.py:870-892`).
3. Any task still found in `RUNNING` (the coordinator died mid-attempt) gets `last_error = "interrupted: process exited while running"`:
   - `on_uncertain="halt"` -> `IN_DOUBT` (`runner.py:898-899`).
   - `on_uncertain="retry"` -> `fail_task` (`RETRY_WAIT` or `FAILED`, `runner.py:900-901`).
4. Calls `run_workflow(...)` to finish remaining tasks. Already `SUCCEEDED` tasks are never re-executed.

## 4. Reviewer Questions & Grounded Answers

- **Q: Can a timed-out thread corrupt SQLite or overwrite a retry's result?**
  No. Only the single coordinator thread holds the SQLite connection (ADR 008), and `del in_flight[fut]` (`runner.py:594`) ensures the abandoned future's return value or exception is never read (`H5` refuted by `test_h5_late_return_does_not_mutate_state_db_or_hooks`).
- **Q: Why didn't you switch `executor="thread"` to daemon threads to eliminate `H2` (exit hang)?**
  Daemon threads are abruptly terminated at interpreter exit without cleanup, which changes default shutdown semantics. Per the Stage 8 decision record (ADR 016), callers needing hard termination should use `executor="process"`.
- **Q: Does killing a timed-out process worker stop child processes it spawned?**
  Yes, after the Stage 8 `H6` fix. `_terminate_process_tree` in `runner.py` kills the full process tree (`taskkill /F /T` on Windows, `os.killpg` on POSIX), verified by `test_h6_process_timeout_kills_grandchild`.
- **Q: Can `WorkflowSupervisor` accidentally retry an `on_uncertain="halt"` task?**
  Not after the Stage 8 `H8` fix. `WorkflowSupervisor.scan_and_heal` (`supervisor.py`) reads `on_uncertain` from `definition_json` and transitions stuck `"halt"` tasks to `in_doubt` with `remedy_applied="NOTIFY"` instead of resetting them to `ready`.
- **Q: Does the engine prevent duplicate side effects automatically on timeout?**
  No. Without a key-honouring downstream service, a slow-but-successful effect repeats up to `max_attempts` (`H7` confirmed). The opt-in protections are forwarding `task.idempotency_key` (or `task.idempotency_key_for(intent)`) and/or setting `on_uncertain="halt"`.
