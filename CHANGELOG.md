# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Fixed
- **Process-tree termination on timeout (`H6`, `src/orchestration_engine/runner.py`)**: Terminates spawned worker descendants on timeout (`taskkill /F /T /PID` on Windows; `/proc` descendant walk + `SIGTERM`/`SIGKILL` on POSIX while keeping the worker in the engine's process group for `os.killpg` crash handling).
- **Supervisor `on_uncertain="halt"` safety (`H8`, `src/orchestration_engine/supervisor.py`)**: `WorkflowSupervisor.scan_and_heal` reads `on_uncertain` from `definition_json` and moves stuck `"halt"` tasks to `in_doubt` (`remedy_applied="NOTIFY"`, `runs.status="failed"`) instead of resetting them to `ready`.
- **DLQ replay double-execution loophole (`src/orchestration_engine/dead_letter.py`)**: `DeadLetterQueue.replay()` now re-raises internal `TypeError` exceptions from `runner_func` and falls back to `runner_func(msg.inputs)` only on call-signature mismatch (`exc.__traceback__.tb_next is None`).
- **SQLite connection leaks (`supervisor.py`, `dead_letter.py`, `lease.py`, `circuit_breaker.py`)**: Explicitly closes SQLite connections opened from file paths via `contextlib.closing` / `_conn_ctx` (stops leaks on Windows and per-heartbeat leaks in `TaskLease`).
- **Deep DAG validation (`src/orchestration_engine/validation.py`)**: Replaced recursive `has_cycle` with iterative 3-color DFS so valid chains below `MAX_TASKS_PER_WORKFLOW=5000` do not hit `RecursionError`.

### Added
- **Stage 8 timeout characterization & walkthrough**: Added `benchmarks/timeout_effects/` (`run_timeout_matrix.py`, `TIMEOUT_RESULTS.md`, 48 matrix trials + H1–H8 probes), `tests/test_timeout_characterization.py`, `tests/test_bug_hunt_fixes.py`, `tests/test_loopholes_and_bottlenecks.py`, `docs/decisions/016-timeout-side-effects.md`, and `docs/walkthrough/timeout-path.md`.

## [1.2.1] - 2026-12-21

### Changed
- **Documentation-only release**: Updates the PyPI package README and documentation without changing runtime behavior.
- **Corrected G8c results**: Separates `CHANGED` (`N1+N2`, 60 trials) from explicit identical-payload repeats (`N3`, 30 trials) and splits `silent_loss` vs `loud_409` conflict outcomes (see the Erratum section of `benchmarks/regenbench/docs/G8_RESULTS.md`, `docs/decisions/015-idempotency-key-scope.md`, `docs/retry-safety.md`, and `README.md`).
- **Environment-labeled benchmark table**: Adds a single-source-of-truth environment comparison table (Linux vs Windows 11, I/O-sleep workload note, and untested hypotheses) in `docs/performance.md`.

## [1.2.0] - 2026-12-20

### Added
- **Opt-In Intent-Scoped Idempotency Key (`Task.idempotency_key_for(intent)`)**: Hashes `task.idempotency_key` with canonical JSON (`sort_keys=True`) of caller-supplied `intent`, leaving `task.idempotency_key` unchanged.
- **G8c Key-Scope Evaluation (`benchmarks/regenbench/docs/G8_RESULTS.md`, `docs/decisions/015-idempotency-key-scope.md`)**: 7,200-trial synthetic benchmark comparing `step_key`, `payload_key`, `intent_key`, and `step_key_conflict` (`409 Conflict`).
- **Multi-Process Crash-Recovery Demo (`examples/crash_recovery_demo.py`, `tests/test_crash_recovery_demo.py`, `docs/demos/crash_recovery_output.txt`)**: Demonstrates killing a coordinator process mid-task with `Process.kill()` and recovering via `resume_run` without re-executing succeeded tasks.

### Fixed
- **Windows Test Compatibility (`tests/test_sandbox.py`)**: Marked the 3 POSIX-only `resource.setrlimit`/fork tests with `@pytest.mark.skipif(sys.platform == "win32", ...)` so Windows runs pass cleanly while Linux CI continues running them.
- **Documentation & Testing-Scope Sync**: Updated `docs/limitations.md`, `README.md`, `docs/api.md`, `mkdocs.yml`, and `docs/index.md` for `v1.2.0`.

## [1.1.0] - 2026-12-20

### Added
- **Deterministic Task Idempotency Keys (`task.idempotency_key`)**: Read-only key derived from `(run_id, task_id)` that remains identical across retries, `resume_run`, and keyed subworkflows (`execute_subworkflow(..., subworkflow_key=...)`).
- **Uncertain Failure Halting (`on_uncertain="halt"`, `TaskState.IN_DOUBT`, `resolve_in_doubt`)**: Moves tasks to `TaskState.IN_DOUBT` on timeout, worker death, unhandled exception, or `RUNNING` state found during `resume_run`, pausing automatic retries until resolved via `resolve_in_doubt(...)` (with audit trail recording and Saga/DLQ integration).
- **G8 Retry-Safety Benchmark (`benchmarks/regenbench/docs/G8_RESULTS.md`)**: Synthetic 5,400-trial evaluation of `before` (`1d4d4d1`), `key` (`task.idempotency_key`), and `halt` (`on_uncertain="halt"`).
- **README Quickstart Regression Test (`tests/test_readme_quickstart.py`)**: Extracts and executes the `README.md` quickstart snippet in CI.

### Fixed
- **`resume_run` Input Persistence**: Persist and restore `task.inputs` in workflow definitions across `resume_run`.
- **Subworkflow Key Guards**: Reject duplicate unkeyed `execute_subworkflow` calls in the same parent attempt and reject reused child `run_id` calls whose definition or inputs differ.
- **Documentation & Quickstart Sync**: Fixed `WorkflowBuilder.task(...)` quickstart example in `README.md`, synced `docs/` and `mkdocs.yml` to `1.1.0` (159 exports), and clarified single-node SQLite vs experimental multi-node stdlib HTTP capabilities.

## [1.0.0] - 2026-11-07

### Added
- **Distributed Work Stealing & Dead Worker Reclamation (`WorkerNodeInfo`, `WorkStealingRegistry`)**: Dynamically balance worker load across cluster nodes by allowing under-utilized workers to steal ready tasks from overloaded peers, with automated heartbeat monitoring and task reclamation from crashed or stalled worker nodes.
- **Historical Backfill & Deterministic Catchup Engine (`CatchupPolicy`, `BackfillWindow`, `BackfillPlan`, `generate_backfill_plan`, `BackfillExecutor`)**: Re-run workflows across historical time windows with deterministic interval stepping, anti-thundering-herd pseudo-random jitter, and catch-up execution policies (`ALL`, `LATEST_ONLY`, `SLIDING_WINDOW`).
- **Multi-Tenant Fair-Share Concurrency & Rate Quotas (`TenantQuota`, `TenantUsage`, `TenantQuotaManager`, `TenantQuotaExceededError`)**: Thread-safe per-tenant concurrency ceilings and token-bucket request rate limit enforcement, isolating tenants from noisy-neighbor starvation.
- **Task Mutation Interceptors & Middleware Pipeline (`TaskExecutionContext`, `Middleware`, `MiddlewarePipeline`, `secret_masking_middleware`, `execution_timer_middleware`, `audit_logging_middleware`)**: Onion-style composable middleware stack wrapping task execution for cross-cutting credential masking, duration timing, and immutable audit logging.
- **Self-Healing Workflow Watchdog & Auto-Supervisor (`AutoRemedy`, `ZombieTaskIncident`, `SupervisorPolicy`, `WorkflowSupervisor`)**: Standalone watchdog daemon inspecting active SQLite runs for deadlocked or abandoned zombie tasks, automatically applying remediation policies (`RETRY`, `ABORT_RUN`, `NOTIFY`) and recording diagnostic incident trails.
- **Enterprise CLI Operational Commands**: Expanded the standalone CLI with `orchestration-engine supervisor` (scan & heal zombie tasks), `orchestration-engine replicate` (start CDC stream server or execute one-shot replica sync), and `orchestration-engine compact` (event log compaction, `.tar.gz` cold archival, and non-blocking database vacuum).
- **Hierarchical Sub-Workflows (`SubWorkflowResult`, `execute_subworkflow`, `make_subworkflow_runner`, `get_subworkflow_tree`)**: Embed child DAGs inside a parent task step with isolated scoped inputs, error propagation, and full hierarchical run tree tracking in SQLite.
- **Incremental DAG Evaluation & Content-Addressable Cache (`compute_task_hash`, `IncrementalStore`, `IncrementalRunResult`, `wrap_incremental`)**: Make/Bazel-style task memoization based on code fingerprints, task inputs, and upstream dependency outputs, instantly skipping unchanged tasks.
- **Adaptive Concurrency & Backpressure Auto-Tuning (`AdaptiveConcurrencyPolicy`, `AdaptiveConcurrencyController`)**: AIMD dynamic concurrency auto-tuning responding in real-time to task latency, transient error spikes, and system CPU load averages.
- **Compressed Blob Offloader for Massive Payloads (`BLOB_MARKER_KEY`, `BlobReference`, `BlobStore`)**: Content-addressed zlib-compressed external blob storage for payloads exceeding threshold sizes, preventing SQLite database and WAL bloat.
- **Multi-Node SQLite Replication & CDC Streaming (`CDCRun`, `CDCEvent`, `CDCOutput`, `CDCBatch`, `CDCReplicationSource`, `CDCReplicationTarget`, `ReplicationServer`, `ReplicationClient`)**: Primary-to-replica Change Data Capture (CDC) streaming over standard library HTTP, replicating runs, events, and outputs across worker nodes.
- **Distributed Idempotency & Exactly-Once Keys (`IdempotencyStore`, `IdempotencyRecord`, `IdempotencyStatus`, `IdempotencyConflictError`, `idempotent`)**: SQLite-backed 3-phase state locking (`PENDING`, `COMMITTED`, `ABORTED`) with TTL expiration and declarative `@idempotent` decorator preventing duplicate operations across retries and distributed triggers.
- **Event-Driven Webhooks & Reactive Topic Bus (`EventBus`, `Event`, `EventSubscription`, `WebhookServer`)**: Wildcard topic pub/sub engine (`orders.*`) paired with a zero-dependency stdlib HTTP webhook server receiving inbound notifications and converting them into DAG event triggers.
- **Run-Scoped Shared Blackboard & Atomic KV Memory (`WorkflowBlackboard`)**: ACID-isolated SQLite shared memory for inter-task communication in complex workflows, featuring optimistic Compare-And-Swap (CAS) and atomic counter increments.
- **Automated Business SLA Deadlines & Escalation Alerts (`SLAMonitor`, `SLAPolicy`, `SLABreachRecord`)**: Per-task SLA tracking with configurable early-warning threshold ratios and automatic escalation breach callbacks.
- **Tiered Cold-Archival & SQLite Log Compaction (`compact_event_log`, `export_cold_archive`, `vacuum_database`)**: Prunes intermediate step events from completed runs into atomic terminal records, exports compressed `.tar.gz` cold storage archives, and performs non-blocking SQLite vacuums to reclaim disk space.
- **Durable Timers & Suspensions (`TimerStore`, `DurableTimer`, `TimerStatus`, `create_sleep_marker`)**: SQLite-persisted durable timers enabling workflows to pause for hours/days and automatically resume without holding open OS threads or worker processes.
- **Runtime Data Contracts (`DataContract`, `Field`, `ContractValidationError`, `enforce_contract`)**: Zero-dependency schema and boundary validation enforcing type safety, value ranges, string lengths, and regex constraints on task inputs and outputs.
- **Chaos Engineering & Fault Injection (`ChaosPolicy`, `ChaosInjector`, `ChaosFaultError`, `with_chaos`)**: Deterministic synthetic failure, latency, and jitter injection to stress-test workflow retries, sagas, and circuit breakers.
- **Time-Travel Inspection & Run Forking (`WorkflowReplaySnapshot`, `time_travel_inspect`, `fork_run_from_task`)**: Reconstruct historical task state snapshots at any event sequence index or timestamp, and fork runs from a failed task checkpoint without re-running earlier steps.
- **Semantic Workflow Versioning & Code Drift Migration (`WorkflowVersionRegistry`, `compute_workflow_hash`, `compare_workflows`, `MigrationPolicy`)**: Deterministic 16-character SHA-256 workflow fingerprints detecting code topology drift, supporting `FAIL_FAST`, `DRAIN`, and `AUTO_MIGRATE` policies.
- **Agentic State Graphs & Cyclic Loops (`StateGraph`, `CompiledStateGraph`, `StateGraphResult`, `StateCheckpointer`, `START`, `END`)**: Cyclic execution graphs for autonomous AI agents, enabling reflection, test critique, and self-correction loops with `max_iterations` bounds and SQLite thread checkpointing.
- **Zero-Memory Streaming Tasks (`StreamPipe`, `run_streaming_pipeline`)**: Constant $O(1)$ memory generator stream processing with an automatic SQLite spill-to-disk spooling ring-buffer when downstream consumers experience backpressure.
- **Priority Scheduling & Fair Multi-Tenant Queuing (`PriorityTaskQueue`, `TaskPriority`)**: Urgency levels (`CRITICAL`, `HIGH`, `DEFAULT`, `BATCH`) combined with per-tenant concurrency throttling to eliminate noisy-neighbor starvation.
- **POSIX Resource Sandboxing (`sandboxed`, `sandboxed_run`, `ResourceLimits`)**: Child-process execution sandbox enforcing kernel-level memory (`RLIMIT_AS`) and CPU (`RLIMIT_CPU`) quotas with automatic timeout termination.
- **Zero-Dependency Distributed Worker Cluster (`CoordinatorServer`, `WorkerAgent`)**: Standalone HTTP coordinator and worker daemons communicating via stdlib `http.server` and `urllib.request` with task polling, heartbeat reporting, and execution leasing.
- **CLI Distributed Commands**: Added `orchestration-engine coordinator` and `orchestration-engine worker`.
- **Distributed Sagas & Compensating Transactions (`run_saga`, `SagaResult`, `SagaStatus`)**: Production-grade Saga pattern executing backward compensating transactions in reverse topological order upon workflow failure.
- **Resilient Circuit Breaker (`CircuitBreaker`, `CircuitState`, `CircuitBreakerOpenError`)**: Thread-safe and SQLite-persisted circuit breaker with `@cb.protect` decorator for fast-failing against down external microservices and LLM endpoints.
- **Dead Letter Queue (`DeadLetterQueue`, `DeadLetterMessage`, `create_dlq_hook`)**: Persistent SQLite DLQ capturing failed task payloads, parameters, error messages, and stack traces with replay and auto-purge support.
- **Distributed Advisory Leases (`TaskLease`, `acquire_lease`, `renew_lease`, `release_lease`)**: Multi-worker mutual exclusion leasing backed by SQLite WAL mode without Redis or ZooKeeper.
- **Dynamic Decision Branching (`evaluate_branch`, `apply_branch_decision`, `BranchDecision`)**: Runtime branch evaluation dynamically activating chosen execution paths and cancelling unselected downstream branches.
- **Stateful Incremental ETL Watermarking (`WatermarkStore`, `Watermark`)**: Persistent checkpoint store for tracking offsets, timestamps, and row IDs across pipeline runs.
- **Dry-Run Execution Plan (`generate_execution_plan`, `ExecutionPlan`, `ExecutionStage`)**: Topological stage partitioning, critical path analysis, and parallelism estimation.
- **CLI Subcommands**: Added `orchestration-engine plan` and `orchestration-engine dlq` (`list`, `purge`).
- **Dynamic Task Mapping & Fan-Out / Fan-In (`map_tasks`, `fan_in_task`)**: Dynamically expand tasks across runtime collections with automatic dependency wiring and downstream aggregator reducer tasks via `builder.map_tasks()`.
- **Cron & Interval Workflow Scheduler (`WorkflowScheduler`, `CronSchedule`, `IntervalSchedule`)**: Zero-dependency 5-field cron parser (`minute hour day month day_of_week`) and background daemon to trigger workflows on recurring schedules.
- **Human-in-the-Loop & External Signals (`SignalBroker`, `default_signal_broker`)**: Persistent SQLite-backed signal coordinator allowing workflows to pause execution awaiting human approval, external verification, or webhook delivery.
- **Structured Tracing & OpenTelemetry Exporters (`TraceExporter`, `Span`)**: Microsecond-accurate span generation exporting Chrome Trace format (Perfetto / Speedscope compatible) and W3C OpenTelemetry JSON.
- **Multi-Process CPU-Bound Runner (`run_workflow_multiprocess`)**: High-throughput execution across separate Python OS processes, bypassing the GIL for CPU-bound data transformations and embeddings.
- **Native `asyncio` Coordinator (`run_workflow_async`)**: High-throughput asynchronous DAG execution engine capable of coordinating 1,000+ concurrent I/O-bound `async def` and sync tasks with non-blocking timeouts (`asyncio.wait_for`) and zero third-party dependencies.
- **Python Decorator Syntax (`@task` & `@workflow`)**: Ergonomic functional authoring API compiling Python functions directly into validated `Workflow` and `Task` DAGs with `.run()` and `await .run_async()`.
- **Token-Bucket Rate Limiter (`TokenBucketRateLimiter`)**: Thread-safe and async-safe rate limiting with decorators (`@limiter.limit`, `@limiter.limit_async`) for defending against LLM and external API HTTP 429 rate limits.
- **Deterministic SQLite Result Caching (`TaskCache`)**: SHA-256 input memoization with optional TTL support, preventing duplicate task executions across runs.

### Removed
- **Embedded Web Dashboard (`src/orchestration_engine/ui.py`, `src/orchestration_engine/web/`)**: Removed the web UI to strictly maintain the library's focus as a lean, zero-dependency orchestration backend. Replaced with richer CLI diagnostic tooling (`plan`, `dlq`).

## [0.9.0] - 2026-10-25

### Added
- Complete production-grade release of Orchestration Engine with zero runtime dependencies.
- Production documentation suite built with MkDocs Material (`docs/`):
  - Architecture, concepts, quickstart, API reference, performance benchmarks, FAQ, and security policy.
- End-to-end multi-step AI Agent Pipeline example (`examples/agent_pipeline.py`) demonstrating rate-limit retry handling, fan-out/fan-in concurrency, and crash-resume.
- Benchmark suite in `benchmarks/` measuring scheduling overhead, SQLite event throughput, and concurrency scaling.
- Security and DoS protections: input size limits (`MAX_WORKFLOW_FILE_SIZE = 10MB`, `MAX_TASKS_PER_WORKFLOW = 5000`, `MAX_DEPENDENCIES_PER_TASK = 500`), 100% parameterized SQL queries, and safe YAML parsing.
- Frozen public API contract with strict SemVer and deprecation policy (`docs/policy.md`).
- Release verification automation (`scripts/verify_release.sh`) and GitHub Actions trusted publishing workflow (`.github/workflows/release.yml`).

### Behavior changes
- Public API frozen to 25 symbols.
- Development Status set to `4 - Beta`.

## [0.6.0] - 2026-10-25

### Added
- Standard library `argparse` CLI: console script `orchestration-engine` and `python -m orchestration_engine`.
  - Commands: `validate`, `run`, `resume`, `status`, `history`, `runs`.
  - Exit code contract: `0` (succeeded), `1` (failed/cancelled), `2` (usage/definition error), `3` (database/internal error).
  - `--json` machine-readable output mode for all commands with stable schema.
  - Dynamic `--runner module:function` loader via `importlib.import_module` with current working directory prepended to `sys.path`.
- Structured logging:
  - Library logger `orchestration_engine` configured with `logging.NullHandler()` to avoid hijacking client application logging.
  - Transitions logged at `INFO`, retries and timeouts at `WARNING`, persistence failures at `ERROR`.
  - Structured `extra` fields: `workflow_id`, `run_id`, `task_id`, `old_state`, `new_state`, `attempt`.
  - CLI global `--log-level [DEBUG|INFO|WARNING|ERROR]` flag.
- Documentation: `docs/cli.md` complete CLI reference and JSON schemas, and ADR 014.
- `examples/runners.py`: Standard runners for CLI and examples.

### Behavior changes
- None to public library API (`orchestration_engine.__all__` remains frozen).

## [0.5.0] - 2026-10-25

### Added
- `TaskResult(ok: bool, output: Any = None, error: str | None = None)`: frozen dataclass allowing task runners to return output payloads.
- `Task.inputs: dict[str, Any]`: Automatically populated with upstream outputs `{dep_id: output}` prior to task dispatch.
- SQLite Schema v2: Added `task_outputs(run_id, task_id, output_json, error)` table with automatic migrations.
- `Hooks`: Safe post-persistence lifecycle callbacks (`on_task_start`, `on_task_succeeded`, `on_task_failed`, `on_task_retry`, `on_workflow_done`). Exceptions in hooks are safely caught and never disrupt execution.
- `WorkflowBuilder`: Ergonomic fluent builder for constructing and validating `Workflow` definitions.
- `workflow_to_dict`: Lossless serializer producing standard JSON-compatible dictionaries that round-trip with `load_workflow_from_json`.
- `workflow.schema.json`: Formal JSON Schema shipped as package data.
- Collect-errors loader: `load_workflow_from_json(..., collect_errors=True)` returns a `WorkflowDefinitionError` with an `.errors` list containing JSON-pointer paths for all schema violations.
- Optional YAML loading: `load_workflow_from_yaml` via optional extra `orchestration-engine[yaml]` using `yaml.safe_load`.
- Examples: `examples/data_flow.py`, `examples/hooks.py`, `examples/builder.py`.

### Behavior changes
- Database schema upgraded to v2 (`PRAGMA user_version = 2`), introducing the `task_outputs` table.
- Task runner can return either `bool` (legacy) or `TaskResult`.
- Outputs must be JSON-serializable; non-serializable outputs are treated as failed attempts with explanatory `last_error` rather than crashing the engine.

## [0.4.0] - 2026-10-25

### Added
- Concurrency control in `run_workflow`, `run_workflow_from_file`, and `resume_run`:
  - `max_concurrency: int = 1`: Allows executing independent ready tasks concurrently up to the configured limit.
  - `executor: Literal["thread", "process", "_inline"] = "thread"`: Selects execution backend.
- Single-Writer Coordinator:
  - Exclusive coordinator thread ownership of all SQLite operations and state transitions, guaranteeing zero thread contention or `sqlite3.ProgrammingError`.
- Process backend (`executor="process"`):
  - Uses `multiprocessing.get_context("spawn")`.
  - Enforces picklability check of `task_runner` before workflow execution starts.
  - On task timeout, worker child process is terminated with `SIGTERM` and forcefully killed with `SIGKILL` after a grace period.
  - Child crashes report exit code in `task.last_error` and enter standard retry/fail lifecycle.
- Internal `_inline` executor for deterministic testing with virtual clocks and fake sleep.

### Behavior changes
- Tasks can run in parallel up to `max_concurrency`. With `max_concurrency=1` and `executor="thread"`, execution order and behavior remain strictly backward compatible.

## [0.3.0] - 2026-10-25

### Behavior changes
- `run_workflow` returns the `run_id` as a string (was `None`).
- Single source of truth: Engine internals read `task.state` directly from `Task` models; `task_states` is maintained automatically as a mirror.
- Resumption after crash: Interrupted tasks in `RUNNING` status are recorded as failed attempts with `error = "interrupted: process exited while running"` and retried or failed per policy.
- Completed tasks in a resumed run are never re-executed.

### Added
- Database schema v1 with `PRAGMA user_version`: automatic migrations from v0, adding `run_id`, `next_retry_at`, and `error` columns to `task_events`.
- `runs` table tracking `run_id`, `workflow_id`, `started_at`, `finished_at`, `status`, and `definition_json`.
- Connection hardening: `journal_mode=WAL`, `synchronous=NORMAL`, `foreign_keys=ON`, `busy_timeout=5000` for file databases.
- `resume_run`: Resumes interrupted workflow runs from SQLite.
- `get_run_status`: Derives workflow status of a run directly from database events.
- `get_run_history`: Retrieves event history tuples for a specific run.
- `list_runs`: Lists recorded runs newest first with optional `workflow_id` filtering.

## [0.2.0] - 2026-10-25

### Behavior changes
- Runner exceptions follow the retry policy: a `task_runner` callable that raises an exception is retried up to `task.retry_policy.max_attempts` instead of immediately transitioning to `FAILED` on attempt 1.
  - Before: `task_runner` exception immediately transitioned task to `FAILED` regardless of `max_attempts`, leaving `task_states` out of sync.
  - After: Exception enters `fail_task` retry path, transitions to `RETRY_WAIT` if attempts remain, syncs `task_states`, and sets `task.last_error = "ExceptionType: message"` (truncated to 2000 chars).
- Non-blocking timeouts: When a task times out, `run_workflow` detaches and moves on immediately without waiting for the worker thread to finish.
- Default timeout: `Task.timeout_seconds` now defaults to `30.0` seconds instead of `1` second. Explicit `None` disables the timeout. Workflows support `default_timeout_seconds`.
- Retry delay timestamp: `next_retry_at` and event timestamps are recorded from completion/failure time instead of pass start time.
- Transitive cancellation: Downstream dependents of CANCELLED or FAILED tasks are cancelled to a fixpoint across direct and transitive dependencies.
- Retry wait scheduling: `run_workflow` waits for tasks in `RETRY_WAIT` state instead of breaking the loop prematurely.
- Configurable database: `get_connection` accepts an explicit path or respects `ORCHESTRATION_ENGINE_DB`, supporting `":memory:"`.
- Sub-second precision and range validation: Seconds (`delay_seconds`, `timeout_seconds`) are floating-point; values are validated (`max_attempts >= 1`, delays/timeouts `>= 0`, booleans rejected).

### Added
- `Task.last_error`: Stores error message or timeout details (`"timeout after Ns"` or `"ExceptionType: message"`).
- `Workflow.default_timeout_seconds`: Optional workflow-level default timeout for tasks.
- Error hierarchy: `OrchestrationError`, `WorkflowDefinitionError`, `WorkflowValidationError`, `PersistenceError`.
- `run_workflow(..., sleep=...)`: Keyword parameter to inject custom sleep implementation for clock-advancing or test virtualization.

## [0.1.0] - 2026-09-26
- Initial release: sequential execution, retries with exponential backoff, timeouts, failure propagation, SQLite append-only event log, JSON workflow loader.
