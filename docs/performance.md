# Performance & Benchmarks

This document records baseline performance metrics for `orchestration-engine`, including scheduling latency, SQLite audit log write throughput, and multi-worker concurrency scaling.

> [!NOTE]
> Benchmarks measure engine overhead and durability performance. They are not run as assertions in continuous integration. To reproduce these measurements, run:
> ```bash
> python -m benchmarks.run_all
> ```

---

## Environment Details

- **Operating System**: `Linux 7.0.0-38-generic (x86_64)`
- **Python Runtime**: `CPython 3.12.13`
- **CPU Architecture**: `24 Logical Cores (x86_64)`
- **Storage**: SSD (ext4)

---

## 1. Scheduling Overhead per Task

Measures the single-writer coordinator loop scheduling overhead and write-ahead state machine transition latency across a linear chain of 500 no-op tasks:

| Metric | Measured Value |
|---|---|
| Total Tasks | 500 |
| Total Wall-Clock Time | 0.3136 s |
| Average Latency per Task | 627.23 µs |
| Scheduling Throughput | 1,594.3 tasks / second |

**Analysis**: Average scheduling overhead per task is under 1 millisecond (~0.62ms), making coordinator overhead negligible compared to typical real-world I/O or LLM response times (100ms - 5000ms).

---

## 2. Event-Log Write Throughput

Measures append-only event-log write speed to an on-disk SQLite database configured with Write-Ahead Logging (`PRAGMA journal_mode = WAL`) and `PRAGMA synchronous = NORMAL`:

| Metric | Measured Value |
|---|---|
| Events Logged | 1,000 |
| Total Time | 0.0224 s |
| Average Write Latency | 22.36 µs |
| Write Throughput | 44,730.5 writes / second |

**Analysis**: WAL mode achieves over 44,000 durable write operations per second, confirming that SQLite write-ahead logging does not bottleneck single-node workflows.

---

## 3. Concurrency Scaling

Measures wall-clock time executing 16 independent tasks (each task sleeping for 50ms) across varying worker concurrency levels using `ThreadPoolExecutor`:

| Concurrency (`max_concurrency`) | Wall-Clock Time (s) | Effective Speedup | Scaling Efficiency |
|---|---|---|---|
| **1** | 0.8105 s | 1.00x | 100% |
| **2** | 0.4077 s | 1.99x | 99.4% |
| **4** | 0.2044 s | 3.97x | 99.1% |
| **8** | 0.1031 s | 7.86x | 98.2% |

**Analysis**: The engine exhibits near-linear speedup as `max_concurrency` scales from 1 to 8 workers on I/O-sleep tasks (overlap of sleeping tasks, not compute scaling).

---

## 4. Environment Comparison (Single Source of Truth)

The two environments below were measured on **different machines** and are **not directly comparable**. Neither WSL nor a running Docker daemon was available on the Windows host for a same-hardware virtualized Linux comparison.

| OS / Filesystem | CPU | Logical Cores | Python | Scheduling (`500` no-op tasks) | SQLite WAL Writes (`1,000` writes) | Concurrency Speedup (`16` × `50ms` I/O-sleep) | Workload Type & Script |
|---|---|---:|---|---|---|---|---|
| `Linux 7.0.0-38-generic (x86_64)` / `ext4` SSD | Unknown model (`x86_64`) | 24 | `3.12.13` | `627.23 µs/task` (`1,594.3 tasks/s`) | `44,730.5 writes/s` (`22.36 µs/write`) | `7.86x` (`98.2%` eff, 8 workers) | Synthetic: `python -m benchmarks.run_all` (single run) |
| `Windows 11 (10.0.26300-SP0)` / `NTFS` Fixed | `13th Gen Intel(R) Core(TM) i7-13700HX` | 24 (16 cores) | `3.12.16` | `322.55 µs/task` (`3,100.3 tasks/s`) | `23,367 writes/s` (`42.79 µs/write`) | `7.64x` (`95.5%` eff, 8 workers) | Synthetic (3x median): `benchmarks/scheduling_overhead.py`, `benchmarks/event_log_throughput.py`, `benchmarks/concurrency_scaling.py` |

*Note:* The `7.86x` and `7.64x` concurrency figures measure **overlap of `time.sleep(0.05)` I/O-sleep tasks**, not CPU-bound compute scaling.

### Hypotheses (Untested)
- **Write throughput difference (`44,730.5/s` on Linux `ext4` vs `23,367/s` on Windows `NTFS`):** *Untested* — likely driven by OS filesystem metadata overhead and `fsync` / WAL flush behavior between `ext4` and `NTFS`.
- **Scheduling latency difference (`627.23 µs` on Linux vs `322.55 µs` on Windows):** *Untested* — may reflect differences in `time.perf_counter()` timer resolution, thread/process scheduling overhead, or single-core boost frequency between the two different CPUs.
