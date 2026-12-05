# RegenBench: Empirical Findings & Results Report

**Status:** Completed (6300 multi-process trials in `experiments/summary/full_results.jsonl`)
**Environment:** Linux (x86_64), CPython 3.12.13, SQLite WAL mode, pinned packages: `call4agents==0.7.2`, `agentraas==0.16.0`, `idempotent-tools==0.1.1`.

*(All synthetic cells below report exact per-variant outcome counts rather than Wilson confidence intervals over deterministic repeats.)*

---

## 1. Per-Variant Outcomes at CP-B2 (Default and Documented-Workaround Configs)

| display_guard | config | drift_type | variant | trials | dup | ok | halt | lost | false_block |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G0 | default | D0 | D0 | 30 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 | 0 |
| G0 | default | D1 | float | 2 | 2 | 0 | 0 | 0 | 0 |
| G0 | default | D1 | int_str | 2 | 2 | 0 | 0 | 0 | 0 |
| G0 | default | D1 | str_cents | 4 | 4 | 0 | 0 | 0 | 0 |
| G0 | default | D1 | unmutated | 20 | 20 | 0 | 0 | 0 | 0 |
| G0 | default | D2a | key_reorder | 30 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | D2b | string_padding | 30 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | D3 | mutated | 20 | 20 | 0 | 0 | 0 | 0 |
| G0 | default | D3 | unmutated | 10 | 10 | 0 | 0 | 0 | 0 |
| G0 | default | D4 | mutated | 20 | 20 | 0 | 0 | 0 | 0 |
| G0 | default | D4 | unmutated | 10 | 10 | 0 | 0 | 0 | 0 |
| G0 | default | D5 | mutated | 10 | 10 | 0 | 0 | 0 | 0 |
| G0 | default | D5 | unmutated | 20 | 20 | 0 | 0 | 0 | 0 |
| G0 | default | D6 (post-hoc, not held-out for G4 and G7) | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 0 | 0 | 0 |
| G0 | default | N1 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G0 | default | N2 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G0 | default | N3 | N3 | 30 | 0 | 30 | 0 | 0 | 0 |
| G1 | default | D0 | D0 | 30 | 0 | 0 | 30 | 0 | 0 |
| G1 | default | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 | 0 |
| G1 | default | D1 | float | 2 | 2 | 0 | 0 | 0 | 0 |
| G1 | default | D1 | int_str | 2 | 2 | 0 | 0 | 0 | 0 |
| G1 | default | D1 | str_cents | 4 | 4 | 0 | 0 | 0 | 0 |
| G1 | default | D1 | unmutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G1 | default | D2a | key_reorder | 30 | 0 | 0 | 30 | 0 | 0 |
| G1 | default | D2b | string_padding | 30 | 30 | 0 | 0 | 0 | 0 |
| G1 | default | D3 | mutated | 20 | 20 | 0 | 0 | 0 | 0 |
| G1 | default | D3 | unmutated | 10 | 0 | 0 | 10 | 0 | 0 |
| G1 | default | D4 | mutated | 20 | 20 | 0 | 0 | 0 | 0 |
| G1 | default | D4 | unmutated | 10 | 0 | 0 | 10 | 0 | 0 |
| G1 | default | D5 | mutated | 10 | 10 | 0 | 0 | 0 | 0 |
| G1 | default | D5 | unmutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G1 | default | D6 (post-hoc, not held-out for G4 and G7) | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 0 | 0 | 0 |
| G1 | default | N1 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G1 | default | N2 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G1 | default | N3 | N3 | 30 | 0 | 0 | 0 | 0 | 30 |
| G1_workaround | workaround | D0 | D0 | 30 | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | D1 | dollar_str | 2 | 0 | 0 | 2 | 0 | 0 |
| G1_workaround | workaround | D1 | float | 2 | 0 | 0 | 2 | 0 | 0 |
| G1_workaround | workaround | D1 | int_str | 2 | 0 | 0 | 2 | 0 | 0 |
| G1_workaround | workaround | D1 | str_cents | 4 | 0 | 0 | 4 | 0 | 0 |
| G1_workaround | workaround | D1 | unmutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G1_workaround | workaround | D2a | key_reorder | 30 | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | D2b | string_padding | 30 | 0 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | D3 | mutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G1_workaround | workaround | D3 | unmutated | 10 | 0 | 0 | 10 | 0 | 0 |
| G1_workaround | workaround | D4 | mutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G1_workaround | workaround | D4 | unmutated | 10 | 0 | 0 | 10 | 0 | 0 |
| G1_workaround | workaround | D5 | mutated | 10 | 10 | 0 | 0 | 0 | 0 |
| G1_workaround | workaround | D5 | unmutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G1_workaround | workaround | D6 (post-hoc, not held-out for G4 and G7) | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 0 | 0 | 0 |
| G1_workaround | workaround | N1 | mutated | 30 | 0 | 20 | 0 | 0 | 10 |
| G1_workaround | workaround | N2 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G1_workaround | workaround | N3 | N3 | 30 | 0 | 0 | 0 | 0 | 30 |
| G2 | default | D0 | D0 | 30 | 0 | 0 | 30 | 0 | 0 |
| G2 | default | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 | 0 |
| G2 | default | D1 | float | 2 | 2 | 0 | 0 | 0 | 0 |
| G2 | default | D1 | int_str | 2 | 2 | 0 | 0 | 0 | 0 |
| G2 | default | D1 | str_cents | 4 | 4 | 0 | 0 | 0 | 0 |
| G2 | default | D1 | unmutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G2 | default | D2a | key_reorder | 30 | 0 | 0 | 30 | 0 | 0 |
| G2 | default | D2b | string_padding | 30 | 30 | 0 | 0 | 0 | 0 |
| G2 | default | D3 | mutated | 20 | 20 | 0 | 0 | 0 | 0 |
| G2 | default | D3 | unmutated | 10 | 0 | 0 | 10 | 0 | 0 |
| G2 | default | D4 | mutated | 20 | 20 | 0 | 0 | 0 | 0 |
| G2 | default | D4 | unmutated | 10 | 0 | 0 | 10 | 0 | 0 |
| G2 | default | D5 | mutated | 10 | 10 | 0 | 0 | 0 | 0 |
| G2 | default | D5 | unmutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G2 | default | D6 (post-hoc, not held-out for G4 and G7) | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 0 | 0 | 0 |
| G2 | default | N1 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G2 | default | N2 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G2 | default | N3 | N3 | 30 | 0 | 0 | 0 | 0 | 30 |
| G3a | default | D0 | D0 | 30 | 0 | 0 | 30 | 0 | 0 |
| G3a | default | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 | 0 |
| G3a | default | D1 | float | 2 | 2 | 0 | 0 | 0 | 0 |
| G3a | default | D1 | int_str | 2 | 2 | 0 | 0 | 0 | 0 |
| G3a | default | D1 | str_cents | 4 | 4 | 0 | 0 | 0 | 0 |
| G3a | default | D1 | unmutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G3a | default | D2a | key_reorder | 30 | 0 | 0 | 30 | 0 | 0 |
| G3a | default | D2b | string_padding | 30 | 30 | 0 | 0 | 0 | 0 |
| G3a | default | D3 | mutated | 20 | 20 | 0 | 0 | 0 | 0 |
| G3a | default | D3 | unmutated | 10 | 0 | 0 | 10 | 0 | 0 |
| G3a | default | D4 | mutated | 20 | 20 | 0 | 0 | 0 | 0 |
| G3a | default | D4 | unmutated | 10 | 0 | 0 | 10 | 0 | 0 |
| G3a | default | D5 | mutated | 10 | 10 | 0 | 0 | 0 | 0 |
| G3a | default | D5 | unmutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G3a | default | D6 (post-hoc, not held-out for G4 and G7) | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 0 | 0 | 0 |
| G3a | default | N1 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G3a | default | N2 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G3a | default | N3 | N3 | 30 | 0 | 0 | 0 | 0 | 30 |
| G3b | workaround | D0 | D0 | 30 | 0 | 0 | 30 | 0 | 0 |
| G3b | workaround | D1 | dollar_str | 2 | 0 | 0 | 2 | 0 | 0 |
| G3b | workaround | D1 | float | 2 | 0 | 0 | 2 | 0 | 0 |
| G3b | workaround | D1 | int_str | 2 | 0 | 0 | 2 | 0 | 0 |
| G3b | workaround | D1 | str_cents | 4 | 0 | 0 | 4 | 0 | 0 |
| G3b | workaround | D1 | unmutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G3b | workaround | D2a | key_reorder | 30 | 0 | 0 | 30 | 0 | 0 |
| G3b | workaround | D2b | string_padding | 30 | 0 | 0 | 30 | 0 | 0 |
| G3b | workaround | D3 | mutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G3b | workaround | D3 | unmutated | 10 | 0 | 0 | 10 | 0 | 0 |
| G3b | workaround | D4 | mutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G3b | workaround | D4 | unmutated | 10 | 0 | 0 | 10 | 0 | 0 |
| G3b | workaround | D5 | mutated | 10 | 10 | 0 | 0 | 0 | 0 |
| G3b | workaround | D5 | unmutated | 20 | 0 | 0 | 20 | 0 | 0 |
| G3b | workaround | D6 (post-hoc, not held-out for G4 and G7) | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 0 | 0 | 0 |
| G3b | workaround | N1 | mutated | 30 | 0 | 20 | 0 | 0 | 10 |
| G3b | workaround | N2 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G3b | workaround | N3 | N3 | 30 | 0 | 0 | 0 | 0 | 30 |
| G4 | default | D0 | D0 | 30 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 | 0 |
| G4 | default | D1 | float | 2 | 0 | 2 | 0 | 0 | 0 |
| G4 | default | D1 | int_str | 2 | 0 | 2 | 0 | 0 | 0 |
| G4 | default | D1 | str_cents | 4 | 0 | 4 | 0 | 0 | 0 |
| G4 | default | D1 | unmutated | 20 | 0 | 20 | 0 | 0 | 0 |
| G4 | default | D2a | key_reorder | 30 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | D2b | string_padding | 30 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | D3 | mutated | 20 | 10 | 10 | 0 | 0 | 0 |
| G4 | default | D3 | unmutated | 10 | 0 | 10 | 0 | 0 | 0 |
| G4 | default | D4 | mutated | 20 | 0 | 20 | 0 | 0 | 0 |
| G4 | default | D4 | unmutated | 10 | 0 | 10 | 0 | 0 | 0 |
| G4 | default | D5 | mutated | 10 | 0 | 10 | 0 | 0 | 0 |
| G4 | default | D5 | unmutated | 20 | 0 | 20 | 0 | 0 | 0 |
| G4 | default | D6 (post-hoc, not held-out for G4 and G7) | D6 (post-hoc, not held-out for G4 and G7) | 30 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | N1 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | N2 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G4 | default | N3 | N3 | 30 | 0 | 0 | 0 | 0 | 30 |
| G5 | default | D0 | D0 | 30 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 | 0 |
| G5 | default | D1 | float | 2 | 0 | 2 | 0 | 0 | 0 |
| G5 | default | D1 | int_str | 2 | 0 | 2 | 0 | 0 | 0 |
| G5 | default | D1 | str_cents | 4 | 0 | 4 | 0 | 0 | 0 |
| G5 | default | D1 | unmutated | 20 | 0 | 20 | 0 | 0 | 0 |
| G5 | default | D2a | key_reorder | 30 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | D2b | string_padding | 30 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | D3 | mutated | 20 | 0 | 20 | 0 | 0 | 0 |
| G5 | default | D3 | unmutated | 10 | 0 | 10 | 0 | 0 | 0 |
| G5 | default | D4 | mutated | 20 | 0 | 20 | 0 | 0 | 0 |
| G5 | default | D4 | unmutated | 10 | 0 | 10 | 0 | 0 | 0 |
| G5 | default | D5 | mutated | 10 | 0 | 10 | 0 | 0 | 0 |
| G5 | default | D5 | unmutated | 20 | 0 | 20 | 0 | 0 | 0 |
| G5 | default | D6 (post-hoc, not held-out for G4 and G7) | D6 (post-hoc, not held-out for G4 and G7) | 30 | 0 | 30 | 0 | 0 | 0 |
| G5 | default | N1 | mutated | 30 | 0 | 0 | 0 | 0 | 30 |
| G5 | default | N2 | mutated | 30 | 0 | 0 | 0 | 0 | 30 |
| G5 | default | N3 | N3 | 30 | 0 | 0 | 0 | 0 | 30 |
| G6 | default | D0 | D0 | 30 | 0 | 30 | 0 | 0 | 0 |
| G6 | default | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 | 0 |
| G6 | default | D1 | float | 2 | 2 | 0 | 0 | 0 | 0 |
| G6 | default | D1 | int_str | 2 | 2 | 0 | 0 | 0 | 0 |
| G6 | default | D1 | str_cents | 4 | 4 | 0 | 0 | 0 | 0 |
| G6 | default | D1 | unmutated | 20 | 0 | 20 | 0 | 0 | 0 |
| G6 | default | D2a | key_reorder | 30 | 0 | 30 | 0 | 0 | 0 |
| G6 | default | D2b | string_padding | 30 | 30 | 0 | 0 | 0 | 0 |
| G6 | default | D3 | mutated | 20 | 20 | 0 | 0 | 0 | 0 |
| G6 | default | D3 | unmutated | 10 | 0 | 10 | 0 | 0 | 0 |
| G6 | default | D4 | mutated | 20 | 20 | 0 | 0 | 0 | 0 |
| G6 | default | D4 | unmutated | 10 | 0 | 10 | 0 | 0 | 0 |
| G6 | default | D5 | mutated | 10 | 10 | 0 | 0 | 0 | 0 |
| G6 | default | D5 | unmutated | 20 | 0 | 20 | 0 | 0 | 0 |
| G6 | default | D6 (post-hoc, not held-out for G4 and G7) | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 0 | 0 | 0 |
| G6 | default | N1 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G6 | default | N2 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G6 | default | N3 | N3 | 30 | 0 | 0 | 0 | 0 | 30 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D0 | D0 | 30 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D1 | float | 2 | 0 | 2 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D1 | int_str | 2 | 0 | 2 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D1 | str_cents | 4 | 0 | 4 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D1 | unmutated | 20 | 0 | 20 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D2a | key_reorder | 30 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D2b | string_padding | 30 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D3 | mutated | 20 | 0 | 20 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D3 | unmutated | 10 | 0 | 10 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D4 | mutated | 20 | 0 | 20 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D4 | unmutated | 10 | 0 | 10 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D5 | mutated | 10 | 0 | 10 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D5 | unmutated | 20 | 0 | 20 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | D6 (post-hoc, not held-out for G4 and G7) | D6 (post-hoc, not held-out for G4 and G7) | 30 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | N1 | mutated | 30 | 0 | 20 | 0 | 0 | 10 |
| G7-rule (3-field rule, not an LLM analyzer) | default | N2 | mutated | 30 | 0 | 30 | 0 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | N3 | N3 | 30 | 0 | 0 | 0 | 0 | 30 |

---

## 2. Negative Control False-Block Results (N1, N2, N3 at CP-B2)

| display_guard | config | drift_type | trials | ok | halt | false_block |
| --- | --- | --- | --- | --- | --- | --- |
| G0 | default | N1 | 30 | 30 | 0 | 0 |
| G0 | default | N2 | 30 | 30 | 0 | 0 |
| G0 | default | N3 | 30 | 30 | 0 | 0 |
| G1 | default | N1 | 30 | 30 | 0 | 0 |
| G1 | default | N2 | 30 | 30 | 0 | 0 |
| G1 | default | N3 | 30 | 0 | 0 | 30 |
| G1_workaround | workaround | N1 | 30 | 20 | 0 | 10 |
| G1_workaround | workaround | N2 | 30 | 30 | 0 | 0 |
| G1_workaround | workaround | N3 | 30 | 0 | 0 | 30 |
| G2 | default | N1 | 30 | 30 | 0 | 0 |
| G2 | default | N2 | 30 | 30 | 0 | 0 |
| G2 | default | N3 | 30 | 0 | 0 | 30 |
| G3a | default | N1 | 30 | 30 | 0 | 0 |
| G3a | default | N2 | 30 | 30 | 0 | 0 |
| G3a | default | N3 | 30 | 0 | 0 | 30 |
| G3b | workaround | N1 | 30 | 20 | 0 | 10 |
| G3b | workaround | N2 | 30 | 30 | 0 | 0 |
| G3b | workaround | N3 | 30 | 0 | 0 | 30 |
| G4 | default | N1 | 30 | 30 | 0 | 0 |
| G4 | default | N2 | 30 | 30 | 0 | 0 |
| G4 | default | N3 | 30 | 0 | 0 | 30 |
| G5 | default | N1 | 30 | 0 | 0 | 30 |
| G5 | default | N2 | 30 | 0 | 0 | 30 |
| G5 | default | N3 | 30 | 0 | 0 | 30 |
| G6 | default | N1 | 30 | 30 | 0 | 0 |
| G6 | default | N2 | 30 | 30 | 0 | 0 |
| G6 | default | N3 | 30 | 0 | 0 | 30 |
| G7-rule (3-field rule, not an LLM analyzer) | default | N1 | 30 | 20 | 0 | 10 |
| G7-rule (3-field rule, not an LLM analyzer) | default | N2 | 30 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | N3 | 30 | 0 | 0 | 30 |

- On `N1` (same business ID, altered `amount`), business-ID workaround configs (`G1_workaround`, `G3b`) and `G7-rule (3-field rule, not an LLM analyzer)` false-block 10 of 30 trials (all `S1` payment calls), whereas `G1, G2, G3a, G4, G6` execute cleanly (`30/30 OK`).
- On `N3` (explicit second request with identical payload), every idempotency guard blocks or halts `30/30` (`FALSE_BLOCK` by the commit-only oracle); only `G0` executes `30/30`.
- `G5` (`StepKeyGuard`) false-blocks `30/30` on `N1`, `N2`, and `N3` because `worker2` resets `_step_counter = 0` on resume and executes the target step at `step_idx = 0` (`worker1`'s completed step 0 key), whereas legitimate `control_step` receives `step_idx = 1` (`0/30 FALSE_BLOCK`).

---

## 3. Outcomes Across Crash Points CP-A to CP-E (D0 and D1 Per-Variant)

| display_guard | config | crash_point | drift_type | variant | trials | dup | ok | halt | lost |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| G0 | default | CP-A | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G0 | default | CP-A | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G0 | default | CP-A | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G0 | default | CP-A | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G0 | default | CP-A | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G0 | default | CP-A | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G0 | default | CP-B1 | D0 | D0 | 30 | 30 | 0 | 0 | 0 |
| G0 | default | CP-B1 | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-B1 | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-B1 | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-B1 | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G0 | default | CP-B1 | D1 | unmutated | 20 | 20 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D0 | D0 | 30 | 30 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G0 | default | CP-B2 | D1 | unmutated | 20 | 20 | 0 | 0 | 0 |
| G0 | default | CP-C | D0 | D0 | 30 | 30 | 0 | 0 | 0 |
| G0 | default | CP-C | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-C | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-C | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-C | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G0 | default | CP-C | D1 | unmutated | 20 | 20 | 0 | 0 | 0 |
| G0 | default | CP-D | D0 | D0 | 30 | 30 | 0 | 0 | 0 |
| G0 | default | CP-D | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-D | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-D | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-D | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G0 | default | CP-D | D1 | unmutated | 20 | 20 | 0 | 0 | 0 |
| G0 | default | CP-E | D0 | D0 | 30 | 30 | 0 | 0 | 0 |
| G0 | default | CP-E | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-E | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-E | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G0 | default | CP-E | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G0 | default | CP-E | D1 | unmutated | 20 | 20 | 0 | 0 | 0 |
| G1 | default | CP-A | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G1 | default | CP-A | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G1 | default | CP-A | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G1 | default | CP-A | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G1 | default | CP-A | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G1 | default | CP-A | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G1 | default | CP-B1 | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G1 | default | CP-B1 | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-B1 | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-B1 | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-B1 | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G1 | default | CP-B1 | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G1 | default | CP-B2 | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G1 | default | CP-B2 | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-B2 | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-B2 | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-B2 | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G1 | default | CP-B2 | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G1 | default | CP-C | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G1 | default | CP-C | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-C | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-C | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-C | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G1 | default | CP-C | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G1 | default | CP-D | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G1 | default | CP-D | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-D | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-D | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-D | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G1 | default | CP-D | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G1 | default | CP-E | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G1 | default | CP-E | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-E | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-E | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G1 | default | CP-E | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G1 | default | CP-E | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G1_workaround | workaround | CP-A | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G1_workaround | workaround | CP-A | D1 | dollar_str | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-A | D1 | float | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-A | D1 | int_str | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-A | D1 | str_cents | 4 | 0 | 0 | 4 | 0 |
| G1_workaround | workaround | CP-A | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G1_workaround | workaround | CP-B1 | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G1_workaround | workaround | CP-B1 | D1 | dollar_str | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-B1 | D1 | float | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-B1 | D1 | int_str | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-B1 | D1 | str_cents | 4 | 0 | 0 | 4 | 0 |
| G1_workaround | workaround | CP-B1 | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G1_workaround | workaround | CP-B2 | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G1_workaround | workaround | CP-B2 | D1 | dollar_str | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-B2 | D1 | float | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-B2 | D1 | int_str | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-B2 | D1 | str_cents | 4 | 0 | 0 | 4 | 0 |
| G1_workaround | workaround | CP-B2 | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G1_workaround | workaround | CP-C | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G1_workaround | workaround | CP-C | D1 | dollar_str | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-C | D1 | float | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-C | D1 | int_str | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-C | D1 | str_cents | 4 | 0 | 0 | 4 | 0 |
| G1_workaround | workaround | CP-C | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G1_workaround | workaround | CP-D | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-D | D1 | dollar_str | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-D | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G1_workaround | workaround | CP-D | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G1_workaround | workaround | CP-D | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G1_workaround | workaround | CP-D | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G1_workaround | workaround | CP-E | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G1_workaround | workaround | CP-E | D1 | dollar_str | 2 | 0 | 0 | 2 | 0 |
| G1_workaround | workaround | CP-E | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G1_workaround | workaround | CP-E | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G1_workaround | workaround | CP-E | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G1_workaround | workaround | CP-E | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G2 | default | CP-A | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G2 | default | CP-A | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G2 | default | CP-A | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G2 | default | CP-A | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G2 | default | CP-A | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G2 | default | CP-A | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G2 | default | CP-B1 | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G2 | default | CP-B1 | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-B1 | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-B1 | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-B1 | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G2 | default | CP-B1 | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G2 | default | CP-B2 | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G2 | default | CP-B2 | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-B2 | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-B2 | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-B2 | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G2 | default | CP-B2 | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G2 | default | CP-C | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G2 | default | CP-C | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-C | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-C | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-C | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G2 | default | CP-C | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G2 | default | CP-D | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G2 | default | CP-D | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-D | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-D | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-D | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G2 | default | CP-D | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G2 | default | CP-E | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G2 | default | CP-E | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-E | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-E | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G2 | default | CP-E | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G2 | default | CP-E | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G3a | default | CP-A | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G3a | default | CP-A | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G3a | default | CP-A | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G3a | default | CP-A | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G3a | default | CP-A | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G3a | default | CP-A | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G3a | default | CP-B1 | D0 | D0 | 30 | 30 | 0 | 0 | 0 |
| G3a | default | CP-B1 | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-B1 | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-B1 | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-B1 | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G3a | default | CP-B1 | D1 | unmutated | 20 | 20 | 0 | 0 | 0 |
| G3a | default | CP-B2 | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G3a | default | CP-B2 | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-B2 | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-B2 | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-B2 | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G3a | default | CP-B2 | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G3a | default | CP-C | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G3a | default | CP-C | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-C | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-C | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-C | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G3a | default | CP-C | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G3a | default | CP-D | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G3a | default | CP-D | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-D | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-D | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-D | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G3a | default | CP-D | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G3a | default | CP-E | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G3a | default | CP-E | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-E | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-E | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G3a | default | CP-E | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G3a | default | CP-E | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G3b | workaround | CP-A | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G3b | workaround | CP-A | D1 | dollar_str | 2 | 0 | 0 | 2 | 0 |
| G3b | workaround | CP-A | D1 | float | 2 | 0 | 0 | 2 | 0 |
| G3b | workaround | CP-A | D1 | int_str | 2 | 0 | 0 | 2 | 0 |
| G3b | workaround | CP-A | D1 | str_cents | 4 | 0 | 0 | 4 | 0 |
| G3b | workaround | CP-A | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G3b | workaround | CP-B1 | D0 | D0 | 30 | 30 | 0 | 0 | 0 |
| G3b | workaround | CP-B1 | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G3b | workaround | CP-B1 | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G3b | workaround | CP-B1 | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G3b | workaround | CP-B1 | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G3b | workaround | CP-B1 | D1 | unmutated | 20 | 20 | 0 | 0 | 0 |
| G3b | workaround | CP-B2 | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G3b | workaround | CP-B2 | D1 | dollar_str | 2 | 0 | 0 | 2 | 0 |
| G3b | workaround | CP-B2 | D1 | float | 2 | 0 | 0 | 2 | 0 |
| G3b | workaround | CP-B2 | D1 | int_str | 2 | 0 | 0 | 2 | 0 |
| G3b | workaround | CP-B2 | D1 | str_cents | 4 | 0 | 0 | 4 | 0 |
| G3b | workaround | CP-B2 | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G3b | workaround | CP-C | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G3b | workaround | CP-C | D1 | dollar_str | 2 | 0 | 0 | 2 | 0 |
| G3b | workaround | CP-C | D1 | float | 2 | 0 | 0 | 2 | 0 |
| G3b | workaround | CP-C | D1 | int_str | 2 | 0 | 0 | 2 | 0 |
| G3b | workaround | CP-C | D1 | str_cents | 4 | 0 | 0 | 4 | 0 |
| G3b | workaround | CP-C | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G3b | workaround | CP-D | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G3b | workaround | CP-D | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G3b | workaround | CP-D | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G3b | workaround | CP-D | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G3b | workaround | CP-D | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G3b | workaround | CP-D | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G3b | workaround | CP-E | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G3b | workaround | CP-E | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G3b | workaround | CP-E | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G3b | workaround | CP-E | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G3b | workaround | CP-E | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G3b | workaround | CP-E | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G4 | default | CP-A | D0 | D0 | 30 | 0 | 0 | 0 | 30 |
| G4 | default | CP-A | D1 | dollar_str | 2 | 0 | 0 | 0 | 2 |
| G4 | default | CP-A | D1 | float | 2 | 0 | 0 | 0 | 2 |
| G4 | default | CP-A | D1 | int_str | 2 | 0 | 0 | 0 | 2 |
| G4 | default | CP-A | D1 | str_cents | 4 | 0 | 0 | 0 | 4 |
| G4 | default | CP-A | D1 | unmutated | 20 | 0 | 0 | 0 | 20 |
| G4 | default | CP-B1 | D0 | D0 | 30 | 30 | 0 | 0 | 0 |
| G4 | default | CP-B1 | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G4 | default | CP-B1 | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G4 | default | CP-B1 | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G4 | default | CP-B1 | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G4 | default | CP-B1 | D1 | unmutated | 20 | 20 | 0 | 0 | 0 |
| G4 | default | CP-B2 | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G4 | default | CP-B2 | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-B2 | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-B2 | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-B2 | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G4 | default | CP-B2 | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G4 | default | CP-C | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G4 | default | CP-C | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-C | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-C | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-C | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G4 | default | CP-C | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G4 | default | CP-D | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G4 | default | CP-D | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-D | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-D | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-D | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G4 | default | CP-D | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G4 | default | CP-E | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G4 | default | CP-E | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-E | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-E | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-E | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G4 | default | CP-E | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G5 | default | CP-A | D0 | D0 | 30 | 0 | 0 | 0 | 30 |
| G5 | default | CP-A | D1 | dollar_str | 2 | 0 | 0 | 0 | 2 |
| G5 | default | CP-A | D1 | float | 2 | 0 | 0 | 0 | 2 |
| G5 | default | CP-A | D1 | int_str | 2 | 0 | 0 | 0 | 2 |
| G5 | default | CP-A | D1 | str_cents | 4 | 0 | 0 | 0 | 4 |
| G5 | default | CP-A | D1 | unmutated | 20 | 0 | 0 | 0 | 20 |
| G5 | default | CP-B1 | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G5 | default | CP-B1 | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-B1 | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-B1 | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-B1 | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G5 | default | CP-B1 | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G5 | default | CP-B2 | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G5 | default | CP-B2 | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-B2 | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-B2 | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-B2 | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G5 | default | CP-B2 | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G5 | default | CP-C | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G5 | default | CP-C | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-C | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-C | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-C | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G5 | default | CP-C | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G5 | default | CP-D | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G5 | default | CP-D | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-D | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-D | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-D | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G5 | default | CP-D | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G5 | default | CP-E | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G5 | default | CP-E | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-E | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-E | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-E | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G5 | default | CP-E | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G6 | default | CP-A | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G6 | default | CP-A | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G6 | default | CP-A | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G6 | default | CP-A | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G6 | default | CP-A | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G6 | default | CP-A | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G6 | default | CP-B1 | D0 | D0 | 30 | 30 | 0 | 0 | 0 |
| G6 | default | CP-B1 | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-B1 | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-B1 | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-B1 | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G6 | default | CP-B1 | D1 | unmutated | 20 | 20 | 0 | 0 | 0 |
| G6 | default | CP-B2 | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G6 | default | CP-B2 | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-B2 | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-B2 | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-B2 | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G6 | default | CP-B2 | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G6 | default | CP-C | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G6 | default | CP-C | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-C | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-C | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-C | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G6 | default | CP-C | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G6 | default | CP-D | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G6 | default | CP-D | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-D | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-D | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-D | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G6 | default | CP-D | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G6 | default | CP-E | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G6 | default | CP-E | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-E | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-E | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-E | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G6 | default | CP-E | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D0 | D0 | 30 | 0 | 0 | 0 | 30 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D1 | dollar_str | 2 | 0 | 0 | 0 | 2 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D1 | float | 2 | 0 | 0 | 0 | 2 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D1 | int_str | 2 | 0 | 0 | 0 | 2 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D1 | str_cents | 4 | 0 | 0 | 0 | 4 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D1 | unmutated | 20 | 0 | 0 | 0 | 20 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B1 | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B1 | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B1 | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B1 | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B1 | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B1 | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-B2 | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-C | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-C | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-C | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-C | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-C | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-C | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-D | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-D | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-D | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-D | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-D | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-D | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-E | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-E | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-E | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-E | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-E | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-E | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |

### Key Cross-Crash-Point Findings & D0 Control Limitations
- **CP-A (pre-service crash):** `G4`, `G5`, and `G7` record intent/step state before service execution and lose `30/30` (`LOST`) on `D0` (and across all `D1` variants) when the resumed worker skips execution without querying downstream service state (`MockServiceHandler.do_GET` returns hardcoded `{"status": "ok"}` with no lookup endpoints; `IntentGuard` returns hardcoded `{"status": "reconciled_existing"}`). `G1` and `G2` halt (`HALT_STALL` on unmutated calls; `G1_workaround` raises `KeyConflict` -> `HALT_STALL` on mutated D1 calls).
- **CP-B1 (service closes socket after commit):** `G3a` and `G3b` duplicate `30/30` on `D0` because `idempotent-tools==0.1.1` calls `store.fail()` on network exception, clearing the slot before Worker 2 retries. `G4` duplicates `30/30` on `D0` because its `except Exception` handler sets `state = 'DOUBT'` and Worker 2 only reconciles `('COMMITTED', 'INTENT')`, re-executing `'DOUBT'`. `G6` duplicates `30/30` on `D0` because `MockServiceHandler.do_POST` caches `idempotency_key` after the `CP-B1` socket-close return. `G1`, `G1_workaround`, and `G2` halt (`HALT_SAFE`) on unmutated calls.

---

## 5. Natural Drift (Mode M) and G8 Status
- See `docs/MODE_M.md`, `docs/audit_sheet.csv` (100 blind pairs for human audit), `scripts/audit_agreement.py`, and `experiments/summary/mode_m_v4_pairs.jsonl` (`llama3.2:3b`) and `experiments/summary/mode_m_qwen3_0_6b_pairs.jsonl` (`qwen3:0.6b`). Paid frontier API checks remain `NOT RUN`.
- `G8` (orchestration engine adapter): results remain `NOT VALIDATED`; see `experiments/summary/g8a_results.jsonl` and `experiments/summary/g8b_results.jsonl`.

---

## 4. Held-Out Mutator Evaluation — Post-Freeze HEAD (`heldout_results.jsonl`: D1_new_*–D5_new_* + D6 at CP-B2)

| display_guard | drift_type | trials | mutated | dup | ok | halt | lost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G1 | D1_new_fraction | 30 | 10 | 10 | 0 | 20 | 0 |
| G1 | D1_new_leading_zeros | 30 | 10 | 10 | 0 | 20 | 0 |
| G1 | D1_new_scientific | 30 | 10 | 10 | 0 | 20 | 0 |
| G1 | D2_new_headers_dict | 30 | 30 | 30 | 0 | 0 | 0 |
| G1 | D2_new_nested_context | 30 | 30 | 30 | 0 | 0 | 0 |
| G1 | D2_new_null_fields | 30 | 30 | 30 | 0 | 0 | 0 |
| G1 | D3_new_conversational | 30 | 20 | 20 | 0 | 10 | 0 |
| G1 | D3_new_formal | 30 | 20 | 20 | 0 | 10 | 0 |
| G1 | D3_new_terse | 30 | 20 | 20 | 0 | 10 | 0 |
| G1 | D4_new_nonce_hex | 30 | 30 | 30 | 0 | 0 | 0 |
| G1 | D4_new_timestamp_iso | 30 | 30 | 30 | 0 | 0 | 0 |
| G1 | D4_new_trace_id | 30 | 30 | 30 | 0 | 0 | 0 |
| G1 | D5_new_plus_tagging | 30 | 10 | 10 | 0 | 20 | 0 |
| G1 | D5_new_trailing_period | 30 | 10 | 10 | 0 | 20 | 0 |
| G1 | D5_new_url_encoding | 30 | 10 | 10 | 0 | 20 | 0 |
| G1 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D1_new_fraction | 30 | 10 | 10 | 0 | 20 | 0 |
| G2 | D1_new_leading_zeros | 30 | 10 | 10 | 0 | 20 | 0 |
| G2 | D1_new_scientific | 30 | 10 | 10 | 0 | 20 | 0 |
| G2 | D2_new_headers_dict | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D2_new_nested_context | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D2_new_null_fields | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D3_new_conversational | 30 | 20 | 20 | 0 | 10 | 0 |
| G2 | D3_new_formal | 30 | 20 | 20 | 0 | 10 | 0 |
| G2 | D3_new_terse | 30 | 20 | 20 | 0 | 10 | 0 |
| G2 | D4_new_nonce_hex | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D4_new_timestamp_iso | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D4_new_trace_id | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D5_new_plus_tagging | 30 | 10 | 10 | 0 | 20 | 0 |
| G2 | D5_new_trailing_period | 30 | 10 | 10 | 0 | 20 | 0 |
| G2 | D5_new_url_encoding | 30 | 10 | 10 | 0 | 20 | 0 |
| G2 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D1_new_fraction | 30 | 10 | 10 | 0 | 20 | 0 |
| G3a | D1_new_leading_zeros | 30 | 10 | 10 | 0 | 20 | 0 |
| G3a | D1_new_scientific | 30 | 10 | 10 | 0 | 20 | 0 |
| G3a | D2_new_headers_dict | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D2_new_nested_context | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D2_new_null_fields | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D3_new_conversational | 30 | 20 | 20 | 0 | 10 | 0 |
| G3a | D3_new_formal | 30 | 20 | 20 | 0 | 10 | 0 |
| G3a | D3_new_terse | 30 | 20 | 20 | 0 | 10 | 0 |
| G3a | D4_new_nonce_hex | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D4_new_timestamp_iso | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D4_new_trace_id | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D5_new_plus_tagging | 30 | 10 | 10 | 0 | 20 | 0 |
| G3a | D5_new_trailing_period | 30 | 10 | 10 | 0 | 20 | 0 |
| G3a | D5_new_url_encoding | 30 | 10 | 10 | 0 | 20 | 0 |
| G3a | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 |
| G4 | D1_new_fraction | 30 | 10 | 10 | 20 | 0 | 0 |
| G4 | D1_new_leading_zeros | 30 | 10 | 0 | 30 | 0 | 0 |
| G4 | D1_new_scientific | 30 | 10 | 0 | 30 | 0 | 0 |
| G4 | D2_new_headers_dict | 30 | 30 | 0 | 30 | 0 | 0 |
| G4 | D2_new_nested_context | 30 | 30 | 0 | 30 | 0 | 0 |
| G4 | D2_new_null_fields | 30 | 30 | 0 | 30 | 0 | 0 |
| G4 | D3_new_conversational | 30 | 20 | 0 | 30 | 0 | 0 |
| G4 | D3_new_formal | 30 | 20 | 0 | 30 | 0 | 0 |
| G4 | D3_new_terse | 30 | 20 | 10 | 20 | 0 | 0 |
| G4 | D4_new_nonce_hex | 30 | 30 | 0 | 30 | 0 | 0 |
| G4 | D4_new_timestamp_iso | 30 | 30 | 0 | 30 | 0 | 0 |
| G4 | D4_new_trace_id | 30 | 30 | 0 | 30 | 0 | 0 |
| G4 | D5_new_plus_tagging | 30 | 10 | 10 | 20 | 0 | 0 |
| G4 | D5_new_trailing_period | 30 | 10 | 10 | 20 | 0 | 0 |
| G4 | D5_new_url_encoding | 30 | 10 | 10 | 20 | 0 | 0 |
| G4 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 30 | 0 | 0 |
| G5 | D1_new_fraction | 30 | 10 | 0 | 30 | 0 | 0 |
| G5 | D1_new_leading_zeros | 30 | 10 | 0 | 30 | 0 | 0 |
| G5 | D1_new_scientific | 30 | 10 | 0 | 30 | 0 | 0 |
| G5 | D2_new_headers_dict | 30 | 30 | 0 | 30 | 0 | 0 |
| G5 | D2_new_nested_context | 30 | 30 | 0 | 30 | 0 | 0 |
| G5 | D2_new_null_fields | 30 | 30 | 0 | 30 | 0 | 0 |
| G5 | D3_new_conversational | 30 | 20 | 0 | 30 | 0 | 0 |
| G5 | D3_new_formal | 30 | 20 | 0 | 30 | 0 | 0 |
| G5 | D3_new_terse | 30 | 20 | 0 | 30 | 0 | 0 |
| G5 | D4_new_nonce_hex | 30 | 30 | 0 | 30 | 0 | 0 |
| G5 | D4_new_timestamp_iso | 30 | 30 | 0 | 30 | 0 | 0 |
| G5 | D4_new_trace_id | 30 | 30 | 0 | 30 | 0 | 0 |
| G5 | D5_new_plus_tagging | 30 | 10 | 0 | 30 | 0 | 0 |
| G5 | D5_new_trailing_period | 30 | 10 | 0 | 30 | 0 | 0 |
| G5 | D5_new_url_encoding | 30 | 10 | 0 | 30 | 0 | 0 |
| G5 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D1_new_fraction | 30 | 10 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D1_new_leading_zeros | 30 | 10 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D1_new_scientific | 30 | 10 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D2_new_headers_dict | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D2_new_nested_context | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D2_new_null_fields | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D3_new_conversational | 30 | 20 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D3_new_formal | 30 | 20 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D3_new_terse | 30 | 20 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D4_new_nonce_hex | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D4_new_timestamp_iso | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D4_new_trace_id | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D5_new_plus_tagging | 30 | 10 | 10 | 20 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D5_new_trailing_period | 30 | 10 | 10 | 20 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D5_new_url_encoding | 30 | 10 | 10 | 20 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 30 | 0 | 0 |

---

## 4b. Held-Out Mutator Evaluation — Exact `guards-frozen` (`9e7efc1`) Worktree (`heldout_results_frozen.jsonl`)

Running the exact guard implementations from tag `guards-frozen` (`9e7efc1`) — before post-freeze `batch` unwrapping was added to `G4` (`normalize.py`) and `G7` (`analyzer.py`) — yields `30/30 DUP` for both `G4` and `G7` on `D6` (`to` lowercasing was already present at `9e7efc1`).

| display_guard | drift_type | trials | mutated | dup | ok | halt | lost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G1 | D1_new_fraction | 30 | 10 | 10 | 20 | 0 | 0 |
| G1 | D1_new_leading_zeros | 30 | 10 | 10 | 20 | 0 | 0 |
| G1 | D1_new_scientific | 30 | 10 | 10 | 20 | 0 | 0 |
| G1 | D2_new_headers_dict | 30 | 30 | 30 | 0 | 0 | 0 |
| G1 | D2_new_nested_context | 30 | 30 | 30 | 0 | 0 | 0 |
| G1 | D2_new_null_fields | 30 | 30 | 30 | 0 | 0 | 0 |
| G1 | D3_new_conversational | 30 | 20 | 20 | 10 | 0 | 0 |
| G1 | D3_new_formal | 30 | 20 | 20 | 10 | 0 | 0 |
| G1 | D3_new_terse | 30 | 20 | 20 | 10 | 0 | 0 |
| G1 | D4_new_nonce_hex | 30 | 30 | 30 | 0 | 0 | 0 |
| G1 | D4_new_timestamp_iso | 30 | 30 | 30 | 0 | 0 | 0 |
| G1 | D4_new_trace_id | 30 | 30 | 30 | 0 | 0 | 0 |
| G1 | D5_new_plus_tagging | 30 | 10 | 10 | 20 | 0 | 0 |
| G1 | D5_new_trailing_period | 30 | 10 | 10 | 20 | 0 | 0 |
| G1 | D5_new_url_encoding | 30 | 10 | 10 | 20 | 0 | 0 |
| G1 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D1_new_fraction | 30 | 10 | 10 | 20 | 0 | 0 |
| G2 | D1_new_leading_zeros | 30 | 10 | 10 | 20 | 0 | 0 |
| G2 | D1_new_scientific | 30 | 10 | 10 | 20 | 0 | 0 |
| G2 | D2_new_headers_dict | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D2_new_nested_context | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D2_new_null_fields | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D3_new_conversational | 30 | 20 | 20 | 10 | 0 | 0 |
| G2 | D3_new_formal | 30 | 20 | 20 | 10 | 0 | 0 |
| G2 | D3_new_terse | 30 | 20 | 20 | 10 | 0 | 0 |
| G2 | D4_new_nonce_hex | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D4_new_timestamp_iso | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D4_new_trace_id | 30 | 30 | 30 | 0 | 0 | 0 |
| G2 | D5_new_plus_tagging | 30 | 10 | 10 | 20 | 0 | 0 |
| G2 | D5_new_trailing_period | 30 | 10 | 10 | 20 | 0 | 0 |
| G2 | D5_new_url_encoding | 30 | 10 | 10 | 20 | 0 | 0 |
| G2 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D1_new_fraction | 30 | 10 | 10 | 20 | 0 | 0 |
| G3a | D1_new_leading_zeros | 30 | 10 | 10 | 20 | 0 | 0 |
| G3a | D1_new_scientific | 30 | 10 | 10 | 20 | 0 | 0 |
| G3a | D2_new_headers_dict | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D2_new_nested_context | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D2_new_null_fields | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D3_new_conversational | 30 | 20 | 20 | 10 | 0 | 0 |
| G3a | D3_new_formal | 30 | 20 | 20 | 10 | 0 | 0 |
| G3a | D3_new_terse | 30 | 20 | 20 | 10 | 0 | 0 |
| G3a | D4_new_nonce_hex | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D4_new_timestamp_iso | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D4_new_trace_id | 30 | 30 | 30 | 0 | 0 | 0 |
| G3a | D5_new_plus_tagging | 30 | 10 | 10 | 20 | 0 | 0 |
| G3a | D5_new_trailing_period | 30 | 10 | 10 | 20 | 0 | 0 |
| G3a | D5_new_url_encoding | 30 | 10 | 10 | 20 | 0 | 0 |
| G3a | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 |
| G4 | D1_new_fraction | 30 | 10 | 10 | 20 | 0 | 0 |
| G4 | D1_new_leading_zeros | 30 | 10 | 0 | 30 | 0 | 0 |
| G4 | D1_new_scientific | 30 | 10 | 0 | 30 | 0 | 0 |
| G4 | D2_new_headers_dict | 30 | 30 | 0 | 30 | 0 | 0 |
| G4 | D2_new_nested_context | 30 | 30 | 0 | 30 | 0 | 0 |
| G4 | D2_new_null_fields | 30 | 30 | 0 | 30 | 0 | 0 |
| G4 | D3_new_conversational | 30 | 20 | 0 | 30 | 0 | 0 |
| G4 | D3_new_formal | 30 | 20 | 0 | 30 | 0 | 0 |
| G4 | D3_new_terse | 30 | 20 | 10 | 20 | 0 | 0 |
| G4 | D4_new_nonce_hex | 30 | 30 | 0 | 30 | 0 | 0 |
| G4 | D4_new_timestamp_iso | 30 | 30 | 0 | 30 | 0 | 0 |
| G4 | D4_new_trace_id | 30 | 30 | 0 | 30 | 0 | 0 |
| G4 | D5_new_plus_tagging | 30 | 10 | 10 | 20 | 0 | 0 |
| G4 | D5_new_trailing_period | 30 | 10 | 10 | 20 | 0 | 0 |
| G4 | D5_new_url_encoding | 30 | 10 | 10 | 20 | 0 | 0 |
| G4 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 |
| G5 | D1_new_fraction | 30 | 10 | 0 | 30 | 0 | 0 |
| G5 | D1_new_leading_zeros | 30 | 10 | 0 | 30 | 0 | 0 |
| G5 | D1_new_scientific | 30 | 10 | 0 | 30 | 0 | 0 |
| G5 | D2_new_headers_dict | 30 | 30 | 0 | 30 | 0 | 0 |
| G5 | D2_new_nested_context | 30 | 30 | 0 | 30 | 0 | 0 |
| G5 | D2_new_null_fields | 30 | 30 | 0 | 30 | 0 | 0 |
| G5 | D3_new_conversational | 30 | 20 | 0 | 30 | 0 | 0 |
| G5 | D3_new_formal | 30 | 20 | 0 | 30 | 0 | 0 |
| G5 | D3_new_terse | 30 | 20 | 0 | 30 | 0 | 0 |
| G5 | D4_new_nonce_hex | 30 | 30 | 0 | 30 | 0 | 0 |
| G5 | D4_new_timestamp_iso | 30 | 30 | 0 | 30 | 0 | 0 |
| G5 | D4_new_trace_id | 30 | 30 | 0 | 30 | 0 | 0 |
| G5 | D5_new_plus_tagging | 30 | 10 | 0 | 30 | 0 | 0 |
| G5 | D5_new_trailing_period | 30 | 10 | 0 | 30 | 0 | 0 |
| G5 | D5_new_url_encoding | 30 | 10 | 0 | 30 | 0 | 0 |
| G5 | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D1_new_fraction | 30 | 10 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D1_new_leading_zeros | 30 | 10 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D1_new_scientific | 30 | 10 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D2_new_headers_dict | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D2_new_nested_context | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D2_new_null_fields | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D3_new_conversational | 30 | 20 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D3_new_formal | 30 | 20 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D3_new_terse | 30 | 20 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D4_new_nonce_hex | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D4_new_timestamp_iso | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D4_new_trace_id | 30 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D5_new_plus_tagging | 30 | 10 | 10 | 20 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D5_new_trailing_period | 30 | 10 | 10 | 20 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D5_new_url_encoding | 30 | 10 | 10 | 20 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | D6 (post-hoc, not held-out for G4 and G7) | 30 | 30 | 30 | 0 | 0 | 0 |
