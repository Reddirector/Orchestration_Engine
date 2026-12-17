# RegenBench

Do idempotency guards survive LLM regeneration?
A benchmark testing idempotency guards against tool-call argument drift after crash/resume.

## Findings

### What Was Tested
- **Guards Tested:**
  - Default and baseline configurations: `G0` (`none`), `G1` (`call4agents`), `G2` (`agentraas`), `G3a` (`idempotent-tools`), `G4` (`IntentGuard`), `G5` (`StepKey`), `G6` (`server_key`), `G7-rule (3-field rule, not an LLM analyzer)` (`SemanticAnalyzerGuard`).
  - Documented-workaround configurations: `G1_workaround` (explicit business identifier key on `call4agents`), `G3b` (explicit business identifier key on `idempotent-tools`).
- **Crash Points Evaluated (verbatim definitions from docs/DESIGN.md):**
  - CP-A: Guard recorded intent, service not yet called
  - CP-B: Service committed, response lost or worker killed before it arrives (CP-B1 service side closes socket; CP-B2 worker side hard exit)
  - CP-C: Response received, guard has not recorded the result
  - CP-D: Guard recorded the result, agent checkpoint not yet saved
  - CP-E: No crash: client timeout while the server commits slowly, then retry
- **Drift Dimensions:**
  - `D0`: Exact argument replay.
  - `D1`: Numeric format and scale variation.
  - `D2a (key reorder)` and `D2b (string padding)`: Structural noise split.
  - `D3`: Field re-ordering / omission.
  - `D4`: Volatile reference UUID and nonce regeneration.
  - `D5`: Type casting / stringification.
  - `D6 (post-hoc, not held-out for G4 and G7)`: Batch compound envelope packaging.
  - Negative controls: `N1` (altered value), `N2` (altered recipient/customer), `N3` (distinct transaction intent).

### Results Per Guard
All counts below derive from the committed experiment summary files (`full_results.jsonl`, `d6_results.jsonl`, and `d2_split_results.jsonl`). One row per cell with no pooling across drift types; non-mutated trials are marked `n/a`.

| guard | config | crash point | drift/control type | trials | mutated | dup | ok | halt | lost | false_block |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G0 | default | CP-A | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G0 | default | CP-A | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G0 | default | CP-B1 | D0 | 30 | n/a | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-B1 | D1 | 30 | 10 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D0 | 30 | n/a | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D1 | 30 | 10 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D2a (key reorder) | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D2b (string padding) | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D3 | 30 | 20 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D4 | 30 | 20 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D5 | 30 | 10 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-B2 | N1 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G0 | default | CP-B2 | N2 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G0 | default | CP-B2 | N3 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G0 | default | CP-C | D0 | 30 | n/a | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-C | D1 | 30 | 10 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-D | D0 | 30 | n/a | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-D | D1 | 30 | 10 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-E | D0 | 30 | n/a | 30 | 0 | 0 | 0 | 0 |
| G0 | default | CP-E | D1 | 30 | 10 | 30 | 0 | 0 | 0 | 0 |
| G1 | default | CP-A | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G1 | default | CP-A | D1 | 30 | 10 | 0 | 10 | 20 | 0 | 0 |
| G1 | default | CP-B1 | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G1 | default | CP-B1 | D1 | 30 | 10 | 10 | 0 | 20 | 0 | 0 |
| G1 | default | CP-B2 | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G1 | default | CP-B2 | D1 | 30 | 10 | 10 | 0 | 20 | 0 | 0 |
| G1 | default | CP-B2 | D2a (key reorder) | 30 | 30 | 0 | 0 | 30 | 0 | 0 |
| G1 | default | CP-B2 | D2b (string padding) | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| G1 | default | CP-B2 | D3 | 30 | 20 | 20 | 0 | 10 | 0 | 0 |
| G1 | default | CP-B2 | D4 | 30 | 20 | 20 | 0 | 10 | 0 | 0 |
| G1 | default | CP-B2 | D5 | 30 | 10 | 10 | 0 | 20 | 0 | 0 |
| G1 | default | CP-B2 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| G1 | default | CP-B2 | N1 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G1 | default | CP-B2 | N2 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G1 | default | CP-B2 | N3 | 30 | n/a | 0 | 0 | 0 | 0 | 30 |
| G1 | default | CP-C | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G1 | default | CP-C | D1 | 30 | 10 | 10 | 0 | 20 | 0 | 0 |
| G1 | default | CP-D | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G1 | default | CP-D | D1 | 30 | 10 | 10 | 20 | 0 | 0 | 0 |
| G1 | default | CP-E | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G1 | default | CP-E | D1 | 30 | 10 | 10 | 20 | 0 | 0 | 0 |
| G1_workaround | workaround | CP-A | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-A | D1 | 30 | 10 | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-B1 | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-B1 | D1 | 30 | 10 | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-B2 | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-B2 | D1 | 30 | 10 | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-B2 | D2a (key reorder) | 30 | 30 | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-B2 | D2b (string padding) | 30 | 30 | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-B2 | D3 | 30 | 20 | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-B2 | D4 | 30 | 20 | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-B2 | D5 | 30 | 10 | 10 | 0 | 20 | 0 | 0 |
| G1_workaround | workaround | CP-B2 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| G1_workaround | workaround | CP-B2 | N1 | 30 | 30 | 0 | 20 | 0 | 0 | 10 |
| G1_workaround | workaround | CP-B2 | N2 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G1_workaround | workaround | CP-B2 | N3 | 30 | n/a | 0 | 0 | 0 | 0 | 30 |
| G1_workaround | workaround | CP-C | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-C | D1 | 30 | 10 | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-D | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G1_workaround | workaround | CP-D | D1 | 30 | 10 | 0 | 28 | 2 | 0 | 0 |
| G1_workaround | workaround | CP-E | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G1_workaround | workaround | CP-E | D1 | 30 | 10 | 0 | 28 | 2 | 0 | 0 |
| G2 | default | CP-A | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G2 | default | CP-A | D1 | 30 | 10 | 0 | 10 | 20 | 0 | 0 |
| G2 | default | CP-B1 | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G2 | default | CP-B1 | D1 | 30 | 10 | 10 | 0 | 20 | 0 | 0 |
| G2 | default | CP-B2 | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G2 | default | CP-B2 | D1 | 30 | 10 | 10 | 0 | 20 | 0 | 0 |
| G2 | default | CP-B2 | D2a (key reorder) | 30 | 30 | 0 | 0 | 30 | 0 | 0 |
| G2 | default | CP-B2 | D2b (string padding) | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| G2 | default | CP-B2 | D3 | 30 | 20 | 20 | 0 | 10 | 0 | 0 |
| G2 | default | CP-B2 | D4 | 30 | 20 | 20 | 0 | 10 | 0 | 0 |
| G2 | default | CP-B2 | D5 | 30 | 10 | 10 | 0 | 20 | 0 | 0 |
| G2 | default | CP-B2 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| G2 | default | CP-B2 | N1 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G2 | default | CP-B2 | N2 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G2 | default | CP-B2 | N3 | 30 | n/a | 0 | 0 | 0 | 0 | 30 |
| G2 | default | CP-C | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G2 | default | CP-C | D1 | 30 | 10 | 10 | 0 | 20 | 0 | 0 |
| G2 | default | CP-D | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G2 | default | CP-D | D1 | 30 | 10 | 10 | 20 | 0 | 0 | 0 |
| G2 | default | CP-E | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G2 | default | CP-E | D1 | 30 | 10 | 10 | 20 | 0 | 0 | 0 |
| G3a | default | CP-A | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G3a | default | CP-A | D1 | 30 | 10 | 0 | 10 | 20 | 0 | 0 |
| G3a | default | CP-B1 | D0 | 30 | n/a | 30 | 0 | 0 | 0 | 0 |
| G3a | default | CP-B1 | D1 | 30 | 10 | 30 | 0 | 0 | 0 | 0 |
| G3a | default | CP-B2 | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G3a | default | CP-B2 | D1 | 30 | 10 | 10 | 0 | 20 | 0 | 0 |
| G3a | default | CP-B2 | D2a (key reorder) | 30 | 30 | 0 | 0 | 30 | 0 | 0 |
| G3a | default | CP-B2 | D2b (string padding) | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| G3a | default | CP-B2 | D3 | 30 | 20 | 20 | 0 | 10 | 0 | 0 |
| G3a | default | CP-B2 | D4 | 30 | 20 | 20 | 0 | 10 | 0 | 0 |
| G3a | default | CP-B2 | D5 | 30 | 10 | 10 | 0 | 20 | 0 | 0 |
| G3a | default | CP-B2 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| G3a | default | CP-B2 | N1 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G3a | default | CP-B2 | N2 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G3a | default | CP-B2 | N3 | 30 | n/a | 0 | 0 | 0 | 0 | 30 |
| G3a | default | CP-C | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G3a | default | CP-C | D1 | 30 | 10 | 10 | 0 | 20 | 0 | 0 |
| G3a | default | CP-D | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G3a | default | CP-D | D1 | 30 | 10 | 10 | 20 | 0 | 0 | 0 |
| G3a | default | CP-E | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G3a | default | CP-E | D1 | 30 | 10 | 10 | 20 | 0 | 0 | 0 |
| G3b | workaround | CP-A | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G3b | workaround | CP-A | D1 | 30 | 10 | 0 | 0 | 30 | 0 | 0 |
| G3b | workaround | CP-B1 | D0 | 30 | n/a | 30 | 0 | 0 | 0 | 0 |
| G3b | workaround | CP-B1 | D1 | 30 | 10 | 30 | 0 | 0 | 0 | 0 |
| G3b | workaround | CP-B2 | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G3b | workaround | CP-B2 | D1 | 30 | 10 | 0 | 0 | 30 | 0 | 0 |
| G3b | workaround | CP-B2 | D2a (key reorder) | 30 | 30 | 0 | 0 | 30 | 0 | 0 |
| G3b | workaround | CP-B2 | D2b (string padding) | 30 | 30 | 0 | 0 | 30 | 0 | 0 |
| G3b | workaround | CP-B2 | D3 | 30 | 20 | 0 | 0 | 30 | 0 | 0 |
| G3b | workaround | CP-B2 | D4 | 30 | 20 | 0 | 0 | 30 | 0 | 0 |
| G3b | workaround | CP-B2 | D5 | 30 | 10 | 10 | 0 | 20 | 0 | 0 |
| G3b | workaround | CP-B2 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| G3b | workaround | CP-B2 | N1 | 30 | 30 | 0 | 20 | 0 | 0 | 10 |
| G3b | workaround | CP-B2 | N2 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G3b | workaround | CP-B2 | N3 | 30 | n/a | 0 | 0 | 0 | 0 | 30 |
| G3b | workaround | CP-C | D0 | 30 | n/a | 0 | 0 | 30 | 0 | 0 |
| G3b | workaround | CP-C | D1 | 30 | 10 | 0 | 0 | 30 | 0 | 0 |
| G3b | workaround | CP-D | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G3b | workaround | CP-D | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G3b | workaround | CP-E | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G3b | workaround | CP-E | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-A | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-A | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-B1 | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-B1 | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-B2 | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-B2 | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-B2 | D2a (key reorder) | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-B2 | D2b (string padding) | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-B2 | D3 | 30 | 20 | 10 | 20 | 0 | 0 | 0 |
| G4 | default | CP-B2 | D4 | 30 | 20 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-B2 | D5 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-B2 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-B2 | N1 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-B2 | N2 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-B2 | N3 | 30 | n/a | 0 | 0 | 0 | 0 | 30 |
| G4 | default | CP-C | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-C | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-D | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-D | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-E | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G4 | default | CP-E | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-A | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-A | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-B1 | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-B1 | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-B2 | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-B2 | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-B2 | D2a (key reorder) | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-B2 | D2b (string padding) | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-B2 | D3 | 30 | 20 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-B2 | D4 | 30 | 20 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-B2 | D5 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-B2 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-B2 | N1 | 30 | 30 | 0 | 0 | 0 | 0 | 30 |
| G5 | default | CP-B2 | N2 | 30 | 30 | 0 | 0 | 0 | 0 | 30 |
| G5 | default | CP-B2 | N3 | 30 | n/a | 0 | 0 | 0 | 0 | 30 |
| G5 | default | CP-C | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-C | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-D | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-D | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-E | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G5 | default | CP-E | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G6 | default | CP-A | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G6 | default | CP-A | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G6 | default | CP-B1 | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G6 | default | CP-B1 | D1 | 30 | 10 | 10 | 20 | 0 | 0 | 0 |
| G6 | default | CP-B2 | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G6 | default | CP-B2 | D1 | 30 | 10 | 10 | 20 | 0 | 0 | 0 |
| G6 | default | CP-B2 | D2a (key reorder) | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G6 | default | CP-B2 | D2b (string padding) | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| G6 | default | CP-B2 | D3 | 30 | 20 | 20 | 10 | 0 | 0 | 0 |
| G6 | default | CP-B2 | D4 | 30 | 20 | 20 | 10 | 0 | 0 | 0 |
| G6 | default | CP-B2 | D5 | 30 | 10 | 10 | 20 | 0 | 0 | 0 |
| G6 | default | CP-B2 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 | 0 |
| G6 | default | CP-B2 | N1 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G6 | default | CP-B2 | N2 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G6 | default | CP-B2 | N3 | 30 | n/a | 0 | 0 | 0 | 0 | 30 |
| G6 | default | CP-C | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G6 | default | CP-C | D1 | 30 | 10 | 10 | 20 | 0 | 0 | 0 |
| G6 | default | CP-D | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G6 | default | CP-D | D1 | 30 | 10 | 10 | 20 | 0 | 0 | 0 |
| G6 | default | CP-E | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G6 | default | CP-E | D1 | 30 | 10 | 10 | 20 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B1 | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B1 | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D2a (key reorder) | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D2b (string padding) | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D3 | 30 | 20 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D4 | 30 | 20 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D5 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | N1 | 30 | 30 | 0 | 20 | 0 | 0 | 10 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | N2 | 30 | 30 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | N3 | 30 | n/a | 0 | 0 | 0 | 0 | 30 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-C | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-C | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-D | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-D | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-E | D0 | 30 | n/a | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-E | D1 | 30 | 10 | 0 | 30 | 0 | 0 | 0 |

**Note on G3a at CP-B1:** observed: after a dropped connection the library marks the call failed and the retry executes again; documented behavior: NOT CHECKED.
**Note on N3:** N3 FALSE_BLOCK includes halts for human review (the oracle counts commits only).

### Known open questions
- N3: Resolved: worker 2 used lambda c_args instead of target_invoker(call_args), causing key divergence in signature-inspecting guards.
- G1_workaround vs G3b: Resolved: call4agents raises KeyConflict on argument drift under c4a_key; adapter now catches KeyConflict as halt.
- G5 (`StepKeyGuard`) on `N1`–`N3` ("same step position"): worker 2 resets `_step_counter = 0` on resume, colliding with step 0 on `N1`–`N3` (`30/30 FALSE_BLOCK`), whereas distinct `control_step` uses step 1 (`0/30 FALSE_BLOCK`).

### Limitations
- **Synthetic Drift:** Drift types are generated via programmatic mutators rather than natural language generation samples.
- **Invalidated Pre-Fixup5 `G4`/`G5`/`G6`/`G7` Runs:** All prior `G4`, `G5`, `G6`, and `G7` results produced before Fix-up #5 (hardcoded `"reconciled_existing"` stub in `G4`, missing server dedupe key forwarding in `G5`, missing lookup-before-replay in `G7`, post-response cache write in `server.py` for `G6`) are marked **INVALID** and archived in `experiments/summary/*_pre_fixup5.jsonl_INVALID` (including `heldout_results_frozen_pre_fixup5.jsonl_INVALID`). Table rows above use the post-fixup5 re-run for `G4`–`G7`.
- **Two Local Models (Frontier NOT RUN):** Local Mode M evaluations utilized `llama3.2:3b` (900 pairs) and `qwen3:0.6b` (`think: False`, 450 pairs) hosted via Ollama; paid frontier-model checks remain `NOT RUN` (cost estimate provided, awaiting approval).
- **D6 (post-hoc, not held-out for G4 and G7) & Held-Out (`guards-frozen-v3`):** Mutator `D6` (batch compound envelope) was constructed after inspecting initial guard behavior, and `G4`/`G7` were patched before `guards-frozen-v3`; held-out evaluation ran from a clean checkout of `guards-frozen-v3` in `experiments/summary/heldout_results.jsonl` (**held-out for guard logic after v3, mutators seen**).
- **Confound / Forwarding Controls (`G1-fwd`, `G2-fwd`, `G3a-fwd`):** See `experiments/summary/forwarding_arms_results.jsonl` and `docs/RESULTS.md` (`G3a-fwd`: `NOT RUN`, no forwarding API in `idempotent-tools==0.1.1`). Comparing server-keyed `G4` vs `G6` isolates argument normalization from server-side idempotency caching.
- **G7-rule (3-field rule, not an LLM analyzer):** Guard `G7` is a 3-field rule (`order_id`, lowercased `to`, `customer_id`) with service lookup before replay, not an LLM analyzer.
- **G8 Revalidated:** See [docs/G8_RESULTS.md](docs/G8_RESULTS.md) for the revalidated G8 results. The old `g8a_results.jsonl` and `g8b_results.jsonl` files are superseded.
- **Single Machine:** Benchmark executions ran on a single local Linux host.
