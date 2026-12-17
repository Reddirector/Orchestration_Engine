from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import pytest

from regenbench.core.outcomes import ControlOutcome, TargetOutcome
from regenbench.harness.runner import TrialRunner


def _before_engine_src() -> Path | None:
    env_override = os.environ.get("REGENBENCH_BEFORE_ENGINE_SRC")
    if env_override:
        p = Path(env_override)
        return p if p.exists() else None
    sibling = Path(__file__).resolve().parents[4] / "engine-1d4d4d1" / "src"
    return sibling if sibling.exists() else None


_BEFORE_SRC = _before_engine_src()


def test_g8_arms_retry_policy_engine_path_and_independent_control(tmp_path: Path) -> None:
    runner = TrialRunner()

    # 1. before arm at CP-B1 D0 (skipped if 1d4d4d1 worktree is not present)
    wd_before = tmp_path / "before_cpb1"
    if _BEFORE_SRC is not None:
        res_before = runner.run_trial("S1", "G8_before", "CP-B1", "D0", seed=0, workdir=wd_before)
        assert (wd_before / "engine_file_w1.txt").read_text(encoding="utf-8").strip().startswith(
            str(_BEFORE_SRC.parent)
        )
        assert res_before.requests_w1 == 3
        assert res_before.target_outcome == TargetOutcome.DUP
        assert res_before.control_outcome == ControlOutcome.OK

    # 2. key arm at CP-B1 D0: imports current engine, max_attempts=3 -> 2 requests in w1
    # (attempt 1 saves key & drops socket; attempt 2 hits server cache & succeeds), 1 commit (OK)
    wd_key = tmp_path / "key_cpb1"
    res_key = runner.run_trial("S1", "G8_key", "CP-B1", "D0", seed=0, workdir=wd_key)
    assert (wd_key / "engine_file_w1.txt").read_text(encoding="utf-8").strip().startswith(
        str(Path(__file__).resolve().parents[3])
    )
    assert res_key.requests_w1 == 2
    assert res_key.target_outcome == TargetOutcome.OK
    assert res_key.target_commits == 1
    assert res_key.control_outcome == ControlOutcome.OK

    # 3. halt arm at CP-B1 D0: imports current engine, halts on first uncertain error (1 req in w1),
    # control is independent so it still runs (ControlOutcome.OK)
    wd_halt = tmp_path / "halt_cpb1"
    res_halt = runner.run_trial("S1", "G8_halt", "CP-B1", "D0", seed=0, workdir=wd_halt)
    assert (wd_halt / "engine_file_w1.txt").read_text(encoding="utf-8").strip().startswith(
        str(Path(__file__).resolve().parents[3])
    )
    assert res_halt.requests_w1 == 1
    assert res_halt.target_outcome == TargetOutcome.HALT_SAFE
    assert res_halt.halted_for_human is True
    assert res_halt.control_outcome == ControlOutcome.OK

    # Verify max_attempts=3 in runs.definition_json for all executed arms
    wds = [wd_key, wd_halt] + ([wd_before] if _BEFORE_SRC is not None else [])
    for wd in wds:
        conn = sqlite3.connect(wd / "orchestration.db")
        try:
            def_json = conn.execute("SELECT definition_json FROM runs").fetchone()[0]
            assert '"max_attempts": 3' in def_json
        finally:
            conn.close()


def test_control_blocked_by_halt_is_separate_from_false_block(tmp_path: Path) -> None:
    from regenbench.core.ledger import EffectLedger
    from regenbench.core.outcomes import OutcomeOracle

    ledger = EffectLedger(tmp_path / "ledger.db")
    ledger.record_effect("intent-t", "payments", "charge", {"amount": 10}, "k1")

    cls_halted = OutcomeOracle.classify(
        ledger=ledger,
        target_intent_id="intent-t",
        control_intent_id="intent-c",
        halted=True,
    )
    assert cls_halted.control_outcome == ControlOutcome.BLOCKED_BY_HALT

    cls_not_halted = OutcomeOracle.classify(
        ledger=ledger,
        target_intent_id="intent-t",
        control_intent_id="intent-c",
        halted=False,
    )
    assert cls_not_halted.control_outcome == ControlOutcome.FALSE_BLOCK


def test_key_cp_e_retries_three_times_and_deduplicates_server_side(tmp_path: Path) -> None:
    runner = TrialRunner()
    wd = tmp_path / "key_cpe"
    res = runner.run_trial("S1", "G8_key", "CP-E", "D0", seed=0, workdir=wd)
    assert res.requests_w1 == 3
    assert res.requests_w2 == 0
    assert res.target_commits == 1
    assert res.target_outcome == TargetOutcome.OK
    assert res.control_outcome == ControlOutcome.OK


def test_mutated_sent_column_helper() -> None:
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import pandas as pd
    from run_g8_full_v2 import add_mutated_sent_column

    df = pd.DataFrame(
        [
            {"drift_type": "D0", "requests_w2": 1},
            {"drift_type": "D1", "requests_w2": 1},
            {"drift_type": "D1", "requests_w2": 0},
            {"drift_type": "N1", "requests_w2": 1},
            {"drift_type": "N1", "requests_w2": 0},
        ]
    )
    out = add_mutated_sent_column(df)
    assert list(out["mutated_sent"]) == [False, True, False, True, False]


@pytest.mark.skipif(
    _BEFORE_SRC is None,
    reason="Requires 1d4d4d1 engine worktree (set REGENBENCH_BEFORE_ENGINE_SRC or sibling engine-1d4d4d1/src)",
)
def test_before_cp_e_uses_same_timeout_and_retries_three_times(tmp_path: Path) -> None:
    runner = TrialRunner()
    wd = tmp_path / "before_cpe"
    res = runner.run_trial("S1", "G8_before", "CP-E", "D0", seed=0, workdir=wd)
    assert res.requests_w1 == 3
    assert res.target_commits == 3
    assert res.target_outcome == TargetOutcome.DUP
    assert res.control_outcome == ControlOutcome.OK

