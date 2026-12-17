# RegenBench: Empirical Findings & Results Report

**Status:** Completed (6300 multi-process trials in `experiments/summary/full_results.jsonl`)
**Environment:** Linux (x86_64), CPython 3.12.13, SQLite WAL mode, pinned packages: `call4agents==0.7.2`, `agentraas==0.16.0`, `idempotent-tools==0.1.1`.

*(All synthetic cells below report exact per-variant outcome counts rather than Wilson confidence intervals over deterministic repeats. Third-party guard results `G1`, `G2`, `G3a` remain preliminary. Prior `G4`–`G7` results in `*_pre_fixup5.jsonl_INVALID` are INVALID.)*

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
- `G5` (`StepKeyGuard`) false-blocks `30/30` on `N1`, `N2`, and `N3` (**same step position**): `worker2` resets `_step_counter = 0` on resume and collides with step `0` (`step_key` matches `worker1` -> server `idempotency_cache` hit), whereas distinct `control_step` receives `step_idx = 1` (`0/30 FALSE_BLOCK`).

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
| G4 | default | CP-A | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G4 | default | CP-A | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-A | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-A | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-A | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G4 | default | CP-A | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G4 | default | CP-B1 | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G4 | default | CP-B1 | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-B1 | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-B1 | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G4 | default | CP-B1 | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G4 | default | CP-B1 | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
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
| G5 | default | CP-A | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G5 | default | CP-A | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-A | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-A | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G5 | default | CP-A | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G5 | default | CP-A | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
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
| G6 | default | CP-B1 | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G6 | default | CP-B1 | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-B1 | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-B1 | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G6 | default | CP-B1 | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G6 | default | CP-B1 | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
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
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D1 | dollar_str | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D1 | float | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D1 | int_str | 2 | 0 | 2 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D1 | str_cents | 4 | 0 | 4 | 0 | 0 |
| G7-rule (3-field rule, not an LLM analyzer) | default | CP-A | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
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

### Key Cross-Crash-Point Findings & Post-Fixup5 Guard Behavior
- **D0 Control (`G4`, `G5`, `G6`, `G7`):** Across all 6 crash points (`CP-A` to `CP-E`), `G4` (real `/lookup` reconciliation on `INTENT`/`DOUBT`), `G5` (step-key forwarded as `Idempotency-Key` + unfinished-step re-execution through atomic server cache), `G6` (atomic server `effects` + `idempotency_cache` SQLite transaction), and `G7-rule` (service `/lookup` before replay) all achieve `30/30 OK` (`1` commit, `0` `DUP`, `0` `LOST`).
- **CP-A (pre-service crash):** `G1`, `G1_workaround`, `G2`, `G3a`, and `G3b` halt (`30/30 HALT-STALL`). `G4`, `G5`, `G6`, and `G7-rule` query/re-execute cleanly (`30/30 OK`).
- **CP-B1 (service closes socket after commit):** `G3a` and `G3b` duplicate (`30/30 DUP` on `D0` because `idempotent-tools==0.1.1` releases the slot on exception). `G1`, `G1_workaround`, and `G2` halt (`HALT-SAFE`) on unmutated calls. `G4`, `G5`, `G6`, and `G7-rule` recover via lookup or transactional server idempotency cache (`30/30 OK` on `D0`).

---

## 5. Natural Drift (Mode M) and G8 Status
- See `docs/MODE_M.md`, `docs/audit_sheet.csv` (100 blind pairs for human audit), `scripts/audit_agreement.py`, and `experiments/summary/mode_m_v4_pairs.jsonl` (`llama3.2:3b`) and `experiments/summary/mode_m_qwen3_0_6b_pairs.jsonl` (`qwen3:0.6b`). Paid frontier API checks remain `NOT RUN`.
- `G8` (orchestration engine adapter): revalidated in [G8_RESULTS.md](G8_RESULTS.md). The old `experiments/summary/g8a_results.jsonl` and `experiments/summary/g8b_results.jsonl` files are superseded.

---

## 4. Held-Out Mutator Evaluation — Clean Checkout of `guards-frozen-v3` (held-out for guard logic after v3, mutators seen)

Evaluated from a clean detached checkout of tag `guards-frozen-v3` (`c4a06aa`) -> `experiments/summary/heldout_results.jsonl`. *(Label: held-out for guard logic after v3, mutators seen.)*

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

## 4c. Server-Key Forwarding Confound Controls (`G1-fwd`, `G2-fwd` at CP-B2; `G3a-fwd` NOT RUN)

- **`G1-fwd` (`call4agents==0.7.2`):** Uses `@call4agents.effect(idempotent_for=3600.0)` and `call4agents.idempotency_key()` forwarded as `Idempotency-Key` -> converts unmutated `HALT-SAFE` trials to `OK`, while mutated trials remain `DUP` because `call4agents` hashes exact unnormalized arguments.
- **`G2-fwd` (`agentraas==0.16.0`):** Uses `agentraas.local.exactly_once` with its documented `idempotency_key` parameter injection (`ar-...`). On `CP-B1` exception (`store.release`), retries deduplicate on the server (`OK`), while on `CP-B2` (`os._exit`), stale `_PENDING` SQLite rows raise `InFlightError` (`HALT-SAFE` on unmutated, `DUP` on mutated).
- **`G3a-fwd` (`idempotent-tools==0.1.1`):** **NOT RUN** — installed `idempotent_tools/decorator.py` exposes no `idempotency_key()` accessor and pops caller `idempotency_key`.
- **Isolating Comparison (`G4` vs `G6` at `CP-B2`):** Both forward keys to the same atomic server cache; `G6` (raw args hash) leaks `DUP` on 100% of mutated `D1, D2b, D3, D4, D5, D6`, whereas `G4` (normalized declared intent) gives `0 DUP` on `D1, D2b, D4, D5, D6` (`10 DUP / 10 OK` on `D3`).

| guard_id | drift_type | variant | trials | dup | ok | halt | lost |
| --- | --- | --- | --- | --- | --- | --- | --- |
| G1-fwd | D0 | D0 | 30 | 0 | 30 | 0 | 0 |
| G1-fwd | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G1-fwd | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G1-fwd | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G1-fwd | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G1-fwd | D1 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G1-fwd | D2a | key_reorder | 30 | 0 | 30 | 0 | 0 |
| G1-fwd | D2b | string_padding | 30 | 30 | 0 | 0 | 0 |
| G1-fwd | D3 | mutated | 20 | 20 | 0 | 0 | 0 |
| G1-fwd | D3 | unmutated | 10 | 0 | 10 | 0 | 0 |
| G1-fwd | D4 | mutated | 20 | 20 | 0 | 0 | 0 |
| G1-fwd | D4 | unmutated | 10 | 0 | 10 | 0 | 0 |
| G1-fwd | D5 | mutated | 10 | 10 | 0 | 0 | 0 |
| G1-fwd | D5 | unmutated | 20 | 0 | 20 | 0 | 0 |
| G2-fwd | D0 | D0 | 30 | 0 | 0 | 30 | 0 |
| G2-fwd | D1 | dollar_str | 2 | 2 | 0 | 0 | 0 |
| G2-fwd | D1 | float | 2 | 2 | 0 | 0 | 0 |
| G2-fwd | D1 | int_str | 2 | 2 | 0 | 0 | 0 |
| G2-fwd | D1 | str_cents | 4 | 4 | 0 | 0 | 0 |
| G2-fwd | D1 | unmutated | 20 | 0 | 0 | 20 | 0 |
| G2-fwd | D2a | key_reorder | 30 | 0 | 0 | 30 | 0 |
| G2-fwd | D2b | string_padding | 30 | 30 | 0 | 0 | 0 |
| G2-fwd | D3 | mutated | 20 | 20 | 0 | 0 | 0 |
| G2-fwd | D3 | unmutated | 10 | 0 | 0 | 10 | 0 |
| G2-fwd | D4 | mutated | 20 | 20 | 0 | 0 | 0 |
| G2-fwd | D4 | unmutated | 10 | 0 | 0 | 10 | 0 |
| G2-fwd | D5 | mutated | 10 | 10 | 0 | 0 | 0 |
| G2-fwd | D5 | unmutated | 20 | 0 | 0 | 20 | 0 |

---

## 4b. Pre-Fixup5 `G4`/`G5`/`G6`/`G7` Results Marked INVALID

All `G4`, `G5`, `G6`, and `G7` results recorded before Fix-up #5 — including `experiments/summary/full_results_pre_fixup5.jsonl_INVALID`, `experiments/summary/d2_split_pre_fixup5.jsonl_INVALID`, `experiments/summary/d6_pre_fixup5.jsonl_INVALID`, `experiments/summary/heldout_results_pre_fixup5.jsonl_INVALID`, and `experiments/summary/heldout_results_frozen_pre_fixup5.jsonl_INVALID` (as well as the pre-fixup5 `heldout_results_frozen.jsonl` snapshot) — are **INVALID** due to the pre-lookup `G4` `"reconciled_existing"` stub, non-forwarded `G5` step key, missing `G7` service lookup, and post-response `server.py` cache write (`G6` `CP-B1`). Section 1–4 above reflect the post-fixup5 re-run for `G4`–`G7` (and `G1`–`G3a` `D1`).
