# Orchestration-Engine

[![PyPI version](https://img.shields.io/pypi/v/orchestration-engine.svg)](https://pypi.org/project/orchestration-engine/)
[![Python versions](https://img.shields.io/pypi/pyversions/orchestration-engine.svg)](https://pypi.org/project/orchestration-engine/)
[![License](https://img.shields.io/badge/license-MIT%20%7C%20Apache--2.0-blue.svg)](https://github.com/Reddirector/Orchestration_Engine/blob/main/LICENSE)
[![CI Status](https://github.com/Reddirector/Orchestration_Engine/actions/workflows/ci.yml/badge.svg)](https://github.com/Reddirector/Orchestration_Engine/actions)

A zero-dependency, SQLite-backed workflow orchestration engine for Python. Define DAG tasks with dependencies, retry policies, timeouts, and uncertainty handling; the engine coordinates scheduling, crash recovery (`resume_run`), deterministic idempotency keys, and an append-only audit trail.

## Installation

```bash
pip install orchestration-engine
# Optional YAML workflow loading:
pip install "orchestration-engine[yaml]"
```

## Quickstart

```python
import time
from orchestration_engine import WorkflowBuilder, get_connection, get_run_status, run_workflow

wf = (
    WorkflowBuilder("wf-1", "example-workflow")
    .task("fetch", "Fetch data", max_attempts=3, timeout_seconds=15.0)
    .task("process", "Process data", dependencies=["fetch"], timeout_seconds=30.0)
    .build()
)

def runner(task) -> bool:
    print(f"Running {task.task_id} (key={task.idempotency_key})")
    return True

conn = get_connection(":memory:")
run_id = run_workflow(wf, {}, time.time, runner, conn)
status = get_run_status(conn, run_id)
print(status)  # succeeded
```

## Core Engine

- **Dependency-aware DAG scheduling**: Tasks execute as soon as all upstream dependencies succeed, passing outputs via `task.inputs`.
- **Retries with exponential backoff**: Transient failures and exceptions retry per `RetryPolicy` (`delay_seconds * 2**(attempt_count - 1)`).
- **Enforced timeouts**: Per-task deadlines (`timeout_seconds`, default `30.0s`) abandon stalled threads or terminate spawned worker processes.
- **Transitive cancellation**: When a task fails permanently, all downstream dependents are cancelled to a fixpoint while independent branches finish.
- **SQLite append-only audit trail**: Write-ahead persistence records every task transition (`runs`, `task_events`) before in-memory state updates.
- **Crash recovery (`resume_run`)**: Restores workflow definitions, `task.inputs`, and `task.idempotency_key` from SQLite without re-executing succeeded tasks.
- **Thread and process concurrency**: Runs tasks concurrently via `executor="thread"` or `executor="process"` coordinated by a single-writer engine loop.

## Retry Safety (G8)

When a worker crashes or times out after committing a side effect (such as an API call or database write), automatic retries or `resume_run` can execute that side effect again.

- **Idempotency key (`task.idempotency_key`)**: Deterministic across retries, `resume_run`, and keyed subworkflows (`execute_subworkflow(..., subworkflow_key=...)`).
- **Uncertain failure halting (`on_uncertain="halt"`)**: Moves tasks on timeout, worker death, unhandled exception, or `RUNNING` at `resume_run` into `TaskState.IN_DOUBT` instead of retrying blindly, pausing for human review via `resolve_in_doubt(...)`.

In a synthetic benchmark with a mock service that honours idempotency keys (30 trials per variant), the v1.0.0 engine duplicated the effect after a crash or timeout at several crash points. Forwarding `task.idempotency_key` prevented those duplicates, including reworded retries, but also blocked genuinely changed requests at the same step (30/30). `on_uncertain='halt'` avoided duplicates by stopping for human review. These are not real-world drift rates.

See [benchmarks/regenbench/docs/G8_RESULTS.md](benchmarks/regenbench/docs/G8_RESULTS.md) for the full 5,400-trial matrix, crash-point breakdown, and limitations. For step-by-step timeout execution and Stage 8 `H1`–`H8` measurements, see [docs/walkthrough/timeout-path.md](docs/walkthrough/timeout-path.md) and [ADR 016](docs/decisions/016-timeout-side-effects.md).

### Idempotency Key Scope

Because the engine cannot distinguish a reworded retry from a genuinely changed request without caller-supplied intent, `Task` provides an opt-in `task.idempotency_key_for(intent)` helper alongside the unchanged step-level `task.idempotency_key`. In the G8c Erratum (`CP-B2` and `CP-C`, deterministic across `3` mock services × `10` seeds `0..9`), on `CHANGED` (`N1+N2`, `60` trials with changed payloads), `step_key` caused `60/60` `silent_loss`, `payload_key` passed `60/60` through (`0` `silent_loss`) while allowing `90/180` duplicates on `D1, D2a, D2b, D3–D5` reworded retries (`6` variants, `180` trials), `step_key_conflict` turned all `60/60` `CHANGED` trials into `loud_conflict` (`409`) errors while raising `90/180` `loud_conflict` errors on `D1, D2a, D2b, D3–D5`, and `intent_key` passed `60/60` `CHANGED` and `30/30` `N3` explicit repeats through with `0/180` reworded-retry duplicates **only because the harness supplied the correct `intent_id` (an oracle)**. See [ADR 015](docs/decisions/015-idempotency-key-scope.md) and [G8_RESULTS.md](benchmarks/regenbench/docs/G8_RESULTS.md#6-erratum-2026-12-20--separating-changed-n1n2-from-n3-explicit-repeat).

## Command-Line Interface (CLI)

```bash
# Validate workflow schema and acyclic structure
orchestration-engine validate examples/simple_workflow.json [--json]

# Dry-run analysis: topological execution stages and critical path
orchestration-engine plan examples/simple_workflow.json [--json]

# Run and resume workflows with SQLite persistence
orchestration-engine run examples/simple_workflow.json --runner examples.runners:run --db workflows.db
orchestration-engine resume <run_id> --runner examples.runners:run --db workflows.db

# Inspect run status, transition history, and run list
orchestration-engine status <run_id> --db workflows.db
orchestration-engine history <run_id> --db workflows.db
orchestration-engine runs --db workflows.db

# Dead Letter Queue, Chrome Trace export, and human-in-the-loop signals
orchestration-engine dlq list --db workflows.db [--json]
orchestration-engine trace <run_id> --db workflows.db -o trace.json
orchestration-engine signal <run_id> approval --payload '{"approved": true}' --db workflows.db

# Watchdog supervisor, CDC replication, event compaction, and multi-node coordinator/worker (experimental, stdlib HTTP)
orchestration-engine supervisor --db workflows.db [--timeout 300] [--remedy RETRY] [--json]
orchestration-engine replicate --serve --host 0.0.0.0 --port 9200 --db primary.db
orchestration-engine compact --db workflows.db --compact --older-than-days 30 --archive-tar cold.tar.gz --vacuum
orchestration-engine coordinator --host 127.0.0.1 --port 9100 --db workflows.db
orchestration-engine worker --coordinator http://127.0.0.1:9100
```

For full CLI documentation, exit codes, and JSON schemas, see [docs/cli.md](docs/cli.md).

## Extended Capabilities

Beyond the core DAG engine, the package includes additional modules organized by theme. All 53 modules in `src/orchestration_engine/` are exercised by `tests/` (`rate_limiter` is tested inside `tests/test_caching_and_limiter.py` rather than a standalone `test_rate_limiter.py`, and `tests/test_sandbox.py` targets POSIX `setrlimit`); multi-feature end-to-end flows in `examples/` use simulated workloads rather than production infrastructure.

<details>
<summary>Expand extended capabilities by theme (Resilience, Multi-Node & Local Coordination, Observability, Scheduling, Data)</summary>

### Resilience
- **Modules**: Sagas (`run_saga`), Circuit Breaker (`CircuitBreaker`), Dead Letter Queue (`DeadLetterQueue`), Idempotency Keys with Deduplication (`IdempotencyStore`, `@idempotent` — at-least-once delivery with dedup), Chaos Injection (`ChaosPolicy`, `ChaosInjector`), Self-Healing Supervisor (`WorkflowSupervisor`), and POSIX Process Sandbox (`sandboxed`, `ResourceLimits`).
- **Verification**: Covered by unit tests (`test_sagas.py`, `test_circuit_breaker.py`, `test_dead_letter.py`, `test_idempotency.py`, `test_chaos.py`, `test_supervisor.py`, `test_sandbox.py` — POSIX `setrlimit` tests target Linux and fail on Windows). Simulated end-to-end flows are in `examples/enterprise_resilience.py`, `examples/chaos_and_replay.py`, `examples/event_driven_idempotency.py`, and `examples/resilience_and_governance.py`.

### Multi-Node & Local Coordination
- **Modules**: Multi-Node HTTP Coordinator & Worker (`CoordinatorServer`, `WorkerAgent` — experimental, stdlib HTTP), Multi-Node SQLite CDC Replication (`CDCReplicationSource`, `CDCReplicationTarget`, `ReplicationServer` — experimental, stdlib HTTP), SQLite-Backed Work Stealing (`WorkStealingRegistry` — single-node / shared-DB), SQLite-Backed Advisory Leases (`acquire_lease`, `TaskLease` — single-node), and Tenant Quotas (`TenantQuotaManager`).
- **Verification**: Covered by local loopback / in-process unit tests (`test_distributed.py`, `test_replication.py`, `test_stealing.py`, `test_lease.py`, `test_quotas.py`); multi-machine cluster deployments are not tested. Simulated showcases are in `examples/nextgen_showcase.py` and `examples/resilience_and_governance.py`.

### Observability
- **Modules**: Chrome Trace / Perfetto Exporter (`TraceExporter`), Time-Travel Replay & Forking (`time_travel_inspect`, `fork_run_from_task`), SLA Monitoring (`SLAMonitor`), Dry-Run Execution Planner (`generate_execution_plan`), and Onion Middleware (`MiddlewarePipeline`, `secret_masking_middleware`).
- **Verification**: Covered by unit tests (`test_tracing.py`, `test_replay.py`, `test_sla.py`, `test_plan.py`, `test_middleware.py`). Simulated demos are in `examples/chaos_and_replay.py` and `examples/resilience_and_governance.py`.

### Scheduling & Control Flow
- **Modules**: Async & Multiprocess Runners (`run_workflow_async`, `run_workflow_multiprocess`), Python Decorators (`@task`, `@workflow`), Recurring Scheduler (`WorkflowScheduler`, `CronSchedule`, `IntervalSchedule`), Historical Backfill (`BackfillExecutor`), Cyclic State Graphs (`StateGraph`), Dynamic Branching (`evaluate_branch`), Dynamic Fan-Out (`map_tasks`, `fan_in_task`), Signals (`SignalBroker`), Durable Timers (`TimerStore`), Priority Queue (`PriorityTaskQueue`), Adaptive Concurrency (`AdaptiveConcurrencyController`), and Subworkflows (`execute_subworkflow`).
- **Verification**: Covered by unit tests (`test_async_runner.py`, `test_process_runner.py`, `test_decorators.py`, `test_scheduler_daemon.py`, `test_backfill.py`, `test_state_graph.py`, `test_branching.py`, `test_dynamic_map.py`, `test_signals.py`, `test_durable_sleep.py`, `test_priority.py`, `test_adaptive.py`, `test_subworkflows.py`). Simulated demos are in `examples/agentic_state_graph.py`, `examples/incremental_and_subworkflows.py`, and `examples/nextgen_showcase.py`.

### Data & Storage
- **Modules**: Chunked Streaming (`StreamPipe`), Blob Offloading (`BlobStore`), Run Blackboard (`WorkflowBlackboard`), Incremental Watermarks (`WatermarkStore`), Result Cache (`TaskCache`), Rate Limiter (`TokenBucketRateLimiter`), Data Contracts (`DataContract`), Event Bus (`EventBus`, `WebhookServer`), Workflow Versioning (`WorkflowVersionRegistry`), Content-Addressable Incremental Execution (`IncrementalStore`), and Retention Compaction (`compact_event_log`, `export_cold_archive`).
- **Verification**: Covered by unit tests (`test_streaming.py`, `test_blobs.py`, `test_blackboard.py`, `test_watermark.py`, `test_caching_and_limiter.py`, `test_contracts.py`, `test_events.py`, `test_versioning.py`, `test_incremental.py`, `test_retention.py`). Simulated demos are in `examples/streaming_pipeline.py`, `examples/event_driven_idempotency.py`, `examples/incremental_and_subworkflows.py`, and `examples/data_flow.py`.

</details>

## Public API

| Name | Purpose |
| --- | --- |
| `Task`, `Workflow` | Core data models (`Task.idempotency_key`, `Task.idempotency_key_for`) |
| `TaskResult` | Result returned by task runners containing `output` and `error` |
| `Hooks` | Post-persistence lifecycle event callbacks |
| `WorkflowBuilder` | Fluent builder for creating and validating workflows |
| `workflow_to_dict` | Serialize a `Workflow` into a JSON-compatible dict |
| `RetryPolicy` | Per-task retry configuration (`max_attempts`, `delay_seconds`) |
| `TaskState`, `WorkflowStatus` | State enums (`PENDING`, `READY`, `RUNNING`, `RETRY_WAIT`, `IN_DOUBT`, `SUCCEEDED`, `FAILED`, `CANCELLED`) |
| `run_workflow` | Run an already-constructed `Workflow`; returns `run_id` |
| `run_workflow_from_file` | Load a JSON workflow file and run it end-to-end |
| `resume_run` | Resume an interrupted workflow run from SQLite |
| `resolve_in_doubt` | Manually resolve an `IN_DOUBT` task as succeeded or retry |
| `load_workflow_from_json` | Parse JSON dict into a `Workflow` (with optional `collect_errors=True`) |
| `load_workflow_from_yaml` | Parse YAML workflow definition (requires `orchestration-engine[yaml]`) |
| `get_workflow_status` | Get a workflow's in-memory overall lifecycle status |
| `get_run_status` | Get run status derived directly from SQLite events |
| `get_workflow_history` | Retrieve ordered event log tuples for a workflow |
| `get_run_history` | Retrieve ordered event log tuples for a specific run |
| `list_runs` | List recorded runs newest first (optionally by `workflow_id`) |
| `get_connection` | Get or initialize SQLite connection with WAL & migrations |
| `run_workflow_async` | Asyncio DAG coordinator for concurrent `async def` and sync tasks |
| `run_workflow_multiprocess` | Multi-process runner bypassing GIL |
| `task`, `workflow` | Functional decorators for authoring Python DAGs |
| `TaskCache` | Deterministic SQLite result memoization with TTL |
| `TokenBucketRateLimiter` | Thread-safe and async-safe token-bucket rate limiter |
| `CronSchedule`, `IntervalSchedule` | 5-field standard cron and interval schedule specifications |
| `WorkflowScheduler` | Recurring background daemon for scheduling workflows |
| `map_tasks`, `fan_in_task` | Dynamic parallel task fan-out and reduction |
| `SignalBroker`, `default_signal_broker` | Human-in-the-loop and external signal broker |
| `SignalTimeoutError` | Raised on signal expiration timeout |
| `TraceExporter`, `Span` | Chrome Trace (Perfetto) and OpenTelemetry W3C trace exporter |
| `force_complete_task` | Programmatically force/false-complete a task with synthetic fallback |
| `run_saga`, `SagaResult`, `SagaStatus` | SQLite-backed Sagas with compensating transaction rollbacks |
| `CircuitBreaker`, `CircuitState`, `CircuitBreakerOpenError` | Persistent resilient circuit breaker for external services |
| `DeadLetterQueue`, `DeadLetterMessage`, `create_dlq_hook` | Dead Letter Queue for failed task capture, triage, and replay |
| `TaskLease`, `acquire_lease`, `renew_lease`, `release_lease`, `get_lease` | SQLite-backed single-node advisory mutual exclusion leasing without Redis |
| `evaluate_branch`, `apply_branch_decision`, `BranchDecision` | Dynamic decision tree evaluation and conditional path routing |
| `WatermarkStore`, `Watermark` | Stateful incremental ETL checkpoint and watermark store |
| `generate_execution_plan`, `ExecutionPlan`, `ExecutionStage` | Dry-run topological execution plan and critical path analyzer |
| `StateGraph`, `CompiledStateGraph`, `StateGraphResult`, `StateCheckpointer`, `START`, `END` | Cyclic state graph engine with reflection loops and thread checkpointing |
| `StreamPipe`, `run_streaming_pipeline` | Zero-memory chunked streaming with SQLite spill-to-disk spooling |
| `PriorityTaskQueue`, `TaskPriority` | Multi-priority scheduling and fair multi-tenant concurrency caps |
| `sandboxed`, `sandboxed_run`, `ResourceLimits` | Isolated subprocess runner with POSIX memory and CPU quotas |
| `CoordinatorServer`, `WorkerAgent` | Multi-node HTTP cluster coordinator and worker agent (experimental, stdlib HTTP) |
| `TimerStore`, `DurableTimer`, `TimerStatus`, `create_sleep_marker` | SQLite-backed durable timers and workflow suspensions |
| `DataContract`, `Field`, `ContractValidationError`, `enforce_contract` | Zero-dependency runtime schema contracts and validation |
| `ChaosPolicy`, `ChaosInjector`, `ChaosFaultError`, `with_chaos` | Pluggable chaos engineering and deterministic fault injection |
| `WorkflowReplaySnapshot`, `time_travel_inspect`, `fork_run_from_task` | Historical time-travel inspection and checkpointed run forking |
| `WorkflowVersionRegistry`, `compute_workflow_hash`, `compare_workflows`, `MigrationPolicy` | Semantic workflow versioning and code drift migration policies |
| `IdempotencyStore`, `IdempotencyRecord`, `IdempotencyStatus`, `IdempotencyConflictError`, `idempotent` | SQLite-backed idempotency keys with deduplication (at-least-once delivery with dedup) |
| `EventBus`, `Event`, `EventSubscription`, `WebhookServer` | Event-driven pub/sub bus with wildcard patterns and stdlib webhook server |
| `WorkflowBlackboard` | Transactional run-scoped KV blackboard with atomic CAS and increments |
| `SLAMonitor`, `SLAPolicy`, `SLABreachRecord` | Proactive SLA deadline tracking, threshold alerts, and breach escalation |
| `compact_event_log`, `export_cold_archive`, `vacuum_database` | Tiered archival, event compaction, and SQLite vacuum maintenance |
| `SubWorkflowResult`, `execute_subworkflow`, `make_subworkflow_runner`, `get_subworkflow_tree` | Hierarchical nested workflows with parent-child run trees |
| `compute_task_hash`, `IncrementalStore`, `IncrementalRunResult`, `wrap_incremental` | Content-addressable incremental task evaluation and caching |
| `AdaptiveConcurrencyPolicy`, `AdaptiveConcurrencyController` | AIMD adaptive concurrency control and system load backpressure |
| `BLOB_MARKER_KEY`, `BlobReference`, `BlobStore` | Content-addressed compressed blob offloading for large payloads |
| `CDCRun`, `CDCEvent`, `CDCOutput`, `CDCBatch`, `CDCReplicationSource`, `CDCReplicationTarget`, `ReplicationServer`, `ReplicationClient` | Multi-node SQLite replication and Change Data Capture (CDC) streaming |
| `WorkerNodeInfo`, `WorkStealingRegistry` | SQLite-backed work stealing, load rebalancing, and dead worker task reclamation |
| `CatchupPolicy`, `BackfillWindow`, `BackfillPlan`, `generate_backfill_plan`, `BackfillExecutor` | Historical backfill planning, anti-thundering-herd jitter, and deterministic interval execution |
| `TenantQuota`, `TenantUsage`, `TenantQuotaManager`, `TenantQuotaExceededError` | Multi-tenant concurrency limits, token-bucket rate limiting, and fair-share isolation |
| `TaskExecutionContext`, `Middleware`, `MiddlewarePipeline`, `secret_masking_middleware`, `execution_timer_middleware`, `audit_logging_middleware` | Composable onion task execution middleware, credential masking, duration timing, and audit logs |
| `AutoRemedy`, `ZombieTaskIncident`, `SupervisorPolicy`, `WorkflowSupervisor` | Self-healing watchdog, stuck/zombie task detection, and automatic remediation policies |
| `OrchestrationError` | Base exception for all engine errors |
| `WorkflowDefinitionError` | Raised on malformed workflow definitions (subclasses `ValueError`) |
| `WorkflowValidationError` | Raised on invalid workflow DAG structure (subclasses `ValueError`) |
| `PersistenceError` | Raised when persistence operations fail (wraps `sqlite3.Error`) |

## Limitations

See [docs/limitations.md](docs/limitations.md) for known design boundaries (thread timeout termination, single-node SQLite coordinator throughput, synthetic G8 retry-safety scope, and POSIX-only `sandbox` limits). Testing covers single-machine multi-process crash recovery ([`examples/crash_recovery_demo.py`](examples/crash_recovery_demo.py), output in [`docs/demos/crash_recovery_output.txt`](docs/demos/crash_recovery_output.txt)) and local loopback HTTP only — not multi-node physical clusters, network partitions, or HPC scale.

## Authorship & Contact

- **Author / Maintainer:** Aditya Kumar ([adityakumarks2008@gmail.com](mailto:adityakumarks2008@gmail.com))
- **Development History:** AI-assisted development with human design decisions, code review, and automated quality gates (tests, type checking, linting, CI).

## License

Dual-licensed under either MIT or Apache 2.0 at your option — see [LICENSE-MIT](LICENSE-MIT) and [LICENSE](LICENSE).
