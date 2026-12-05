# Guard Verification Notes

Recorded versions pinned in `pyproject.toml` and `uv.lock`:

- `call4agents`: **0.7.2** (latest on PyPI, installed and verified; auto-registers pytest plugin `call4agents`)
- `agentraas`: **0.16.0** (installed and verified)
- `idempotent-tools`: **0.1.1** (installed and verified)

### pytest plugin: `call4agents`
- Entry-point: `call4agents = call4agents.pytest_plugin`
- Functionality: Provides pytest test fixtures/hooks for tracing agent steps and recording tool invocations during test runs.
- Compatibility verification: Tested with `-p no:call4agents` and with plugin enabled. All test suites run identically and pass.

## Empirical 10-line Experiment: call4agents 0.7.2
- API setup: `call4agents.init(path=...)`, `with call4agents.run(run_id):`, and `@call4agents.effect`.
- Observation:
  1. Identical call (`charge('ord_1', 10)` twice within same `run_id`): cached on retry (0 secondary executions).
  2. Drifted argument (`charge('ord_1', 10.0)`): treated as a brand new action and executed a second time (total executions = 2).
- Result: Directly confirms documented limit. `call4agents` default keying keys on exact arguments.

## Empirical 10-line Experiment: idempotent-tools 0.1.1
- API setup: `@idempotent(backend=SQLiteBackend(db_path=...), key_fn=..., context=...)`.
- `default_key_fn` behavior:
  Hashes `func.__name__` + JSON-serialized args/kwargs. If `context` is supplied, it salts the hash: `sha256(f"{context}:{digest}")`.
- Observation:
  1. Default keying (`G3a`): Identical calls return cached output. Drifted calls (`10` vs `10.0`) yield different JSON serialization, producing different hash digests and re-executing (total calls = 2).
  2. With `context=` (`G3b`): Because `default_key_fn` salts the argument digest rather than replacing it, argument drift still changes the digest unless a custom `key_fn` (e.g. key on `context` alone) is supplied. Documented workaround test will include `key_fn=lambda f, a, kw, ctx: str(ctx)`.

## Empirical Experiment: agentraas 0.16.0
- Package inspection:
  Exposes `protect(...)` and `Client(...)`.
  Requires an `agentraas_key` to connect to a proxy gateway (`base_url` default or self-hosted) which communicates via Redis to coordinate deduplication slots.
  For local hermetic benchmarking without cloud API keys, `G2` adapter simulates the server/client deduplication rule (exact request hash, SQLite/in-process store) and can connect to a local mock gateway endpoint if configured.

## Guard Freezing and Held-Out Set
- **Guard Freeze Point:** Prior `guards-frozen` (`9e7efc1`) / `guards-frozen-v2` (`3e02ac8`) held-out runs for `G4`/`G7` are superseded and marked **INVALID** (`heldout_results_frozen_pre_fixup5.jsonl_INVALID`). After Fix-up #5 and adding `G1-fwd`/`G2-fwd`, tag **`guards-frozen-v3`** (`c4a06aa`) was created with no guard edits afterward; held-out re-evaluation from a clean checkout of `guards-frozen-v3` is saved in `experiments/summary/heldout_results.jsonl` (**held-out for guard logic after v3, mutators seen**).
- **Forwarding Arms (`G1-fwd`, `G2-fwd`, `G3a-fwd`):** `call4agents==0.7.2` provides `idempotent_for=` + `call4agents.idempotency_key()` (`G1-fwd`); `agentraas==0.16.0` `agentraas.local.exactly_once` provides `idempotency_key` parameter injection (`G2-fwd`); `idempotent-tools==0.1.1` (`decorator.py`) has no accessor or parameter injection to forward its internal key (`G3a-fwd`: `NOT RUN`).
- **Held-Out Mutator Set (`D1_new_*`–`D5_new_*`, `D6`):** Authored in `heldout_mutators.py` on 2026-11-15 (commit `28c7b75` / `48248e3`). Held-out evaluation against the exact `guards-frozen` (`9e7efc1`) guard implementations is saved in `experiments/summary/heldout_results_frozen.jsonl`.
- **Post-Hoc Edits (`D6 (post-hoc, not held-out for G4 and G7)`):** `D6` (batch compound envelope) is NOT held-out for `G4` or `G7`: both `G4` (`normalize.py`) and `G7` (`analyzer.py`) were patched *after* `guards-frozen` (`9e7efc1`) to unwrap `"batch"` envelopes (plus swallowed-exception tracking). On `guards-frozen`, both `G4` and `G7` failed `D6` with `30/30 DUP`, whereas on `HEAD` both pass `30/30 OK`. `D6` is therefore labeled `D6 (post-hoc, not held-out for G4 and G7)`.
- **No Server Lookup Endpoints Implemented:** `MockServiceHandler.do_GET` in `src/regenbench/services/server.py` returns hardcoded `{"status": "ok"}`, and `IntentGuard` in `src/regenbench/guards/intentguard/guard.py` returns hardcoded `{"status": "reconciled_existing", "intent_key": intent_key}` for `INTENT` rows without querying the downstream service ledger.

## Documented Workaround Configurations
- **G1_workaround (`call4agents`):** Uses explicit `c4a_key` set to the business identifier (`order_id`, `to`, `customer_id`), bypassing volatile reference fields or numeric format drift.
- **G3b (`idempotent-tools`):** Configured with custom `key_fn` that extracts the business identifier (`order_id`, `to`, `customer_id`) rather than hashing the full argument payload.

