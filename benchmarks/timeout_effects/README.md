# Timeout Side-Effects Characterization (`benchmarks/timeout_effects`)

Deterministic probes for Stage 8 hypotheses `H1`–`H8` covering both `executor="thread"` and `executor="process"`.

## Run

```powershell
uv run python benchmarks/timeout_effects/run_timeout_matrix.py
```

Each matrix cell runs 3 trials across `executor` (`thread`, `process`) × `honour_keys` (`False`, `True`) × `on_uncertain` (`retry`, `halt`) × `latency_mode` (`fast_under_timeout`, `late_over_timeout`) = 48 trials total.
