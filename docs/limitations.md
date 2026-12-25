# Known Limitations & Design Boundaries

`orchestration-engine` prioritizes simplicity, correctness, and zero runtime dependencies over multi-node distributed complexity. 

The following known limitations and non-goals are deliberate design trade-offs:

---

## 1. Thread Timeouts Cannot Forcefully Terminate Threads

In the Thread backend (`executor="thread"`):
- When a task reaches its `timeout_seconds`, the coordinator marks the task attempt as timed out, schedules a retry or failure, and moves forward.
- However, standard Python threads cannot be forcefully killed from the outside without unsafe native CPython hacks.
- If a thread is stuck inside a blocking C call (e.g., an uncooperative network socket without a socket-level timeout), the underlying thread will remain alive until it returns or the process exits.
- **Measured Stage 8 consequences (`executor="thread"`, ADR 016):**
  - A late side effect from a timed-out thread can land after a retry's effect when the service does not honour idempotency keys (`H1`).
  - A stuck non-daemon pool thread can delay interpreter exit after `run_workflow` returns (`H2`; measured `2.172s` exit hang on a `2.0s` stuck task with `0.1s` timeout).
  - Repeated timed-out `run_workflow` calls accumulate live background threads until the blocked calls return (`H4`).
  - The pool caps real active threads at `max_concurrency`, but the coordinator removes timed-out futures from `in_flight` immediately (`runner.py:594`), so a queued follow-up task's timeout clock starts while waiting behind the stuck thread (`H3`).

> **Mitigation**: Use `executor="process"` if hard termination via process-tree kill (`taskkill /F /T` on Windows; `os.killpg` on POSIX) is strictly required. Use `on_uncertain="halt"` and/or forward `task.idempotency_key` to prevent duplicate side effects on retry (`H7`).

---

## 2. Single-Node Execution (No Distributed Coordination)

- `orchestration-engine` coordinates tasks on a single machine using SQLite and local processes or threads.
- It does **not** support multi-machine scheduling (e.g., Celery, Airflow, Temporal, Ray).
- It does not integrate with message brokers (RabbitMQ, Kafka, Redis).

---

## 3. SQLite Single-Writer Bottleneck

- While WAL mode enables high write throughput, all transitions route through the single coordinator loop.
- The engine is optimized for multi-step AI and data pipelines where task duration ranges from hundreds of milliseconds to minutes, rather than millions of micro-tasks per second.

---

## 4. No Built-In Cron Scheduler or Web UI

- The engine provides on-demand execution and resume via Python APIs and the CLI.
- Recurring cron schedules, backfilling, and web dashboards are out of scope and should be handled by external schedulers (e.g., systemd timers, cron, GitHub Actions).

---

## 5. Retry Safety & `IN_DOUBT` Scope

- `task.idempotency_key` only prevents duplicate side effects if the downstream service honours `Idempotency-Key` headers; if the service deduplicates solely by key without checking payload equivalence, genuinely changed retries at the same step are also blocked (`30/30` in the synthetic G8 benchmark).
- `on_uncertain="halt"` (`TaskState.IN_DOUBT`) stops execution for human review via `resolve_in_doubt` rather than classifying argument drift automatically.
- The G8 benchmark uses synthetic mutations and a local SQLite-backed mock server (`MockServicesServer`), not real-world drift rates.

---

## 6. Testing Scope & Platform Boundaries

- **Single machine, multiple OS processes, loopback only:** All tests and demos run on a single host using local threads, spawned OS processes (`executor="process"`), or `127.0.0.1` loopback HTTP. The engine is **not** tested across physical nodes, real network partitions, or at HPC scale.
- **Crash scenarios covered vs. not covered:** Multi-process worker/coordinator kill recovery (`Process.kill()` + `resume_run`) is demonstrated in [`examples/crash_recovery_demo.py`](https://github.com/Reddirector/Orchestration_Engine/blob/main/examples/crash_recovery_demo.py) (sample output: [`docs/demos/crash_recovery_output.txt`](demos/crash_recovery_output.txt)) and tested in `tests/test_crash_recovery_demo.py` and `tests/test_crash_resume.py`. Network partitions, coordinator-state split-brain, clock skew, and disk/filesystem corruption are **not** tested.
- **Module & platform coverage:** All 53 modules in `src/orchestration_engine/` are exercised by `tests/` (`rate_limiter` is tested inside `tests/test_caching_and_limiter.py` rather than a dedicated `test_rate_limiter.py`). Three tests in `tests/test_sandbox.py` require POSIX `resource.setrlimit`/fork semantics and are skipped on Windows (`sys.platform == "win32"`), while running on Linux CI.
- **Experimental multi-node HTTP:** `CoordinatorServer` / `WorkerAgent` and `ReplicationServer` / `ReplicationClient` are experimental stdlib HTTP modules tested only on local loopback in `tests/test_distributed.py` and `tests/test_replication.py`.
- **Remaining connection-lifecycle & signal follow-ups:** Connection closing via `contextlib.closing` has been applied to `supervisor.py`, `dead_letter.py`, `lease.py`, and `circuit_breaker.py` (PR #13, PR #14); other secondary modules (`distributed.py`, `state_graph.py`, `streaming.py`, `watermark.py`, `sagas.py`, `backfill.py`, `stealing.py`, `blackboard.py`, `durable_sleep.py`, `idempotency.py`, `incremental.py`, `replication.py`) still use `get_connection(...)` without explicit closing. `signals.py:106` calls `asyncio.get_event_loop()` inside `send_signal`, which can raise `RuntimeError` if called from a worker thread with no event loop.
