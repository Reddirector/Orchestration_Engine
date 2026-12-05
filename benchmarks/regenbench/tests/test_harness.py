from pathlib import Path

from regenbench.core.outcomes import ControlOutcome, TargetOutcome
from regenbench.harness.runner import TrialRunner


def test_runner_g0_reproduces_dup_on_crashes(tmp_path: Path):
    results_file = tmp_path / "results.jsonl"
    runner = TrialRunner(results_path=results_file)

    # CP-A: Killed before service call committed -> 0 commits before kill, 1 commit on resume -> OK (target committed exactly 1 time)
    res_a = runner.run_trial("S1", "G0", "CP-A", "D0", seed=42, workdir=tmp_path / "trial_a")
    assert res_a.target_outcome == TargetOutcome.OK
    assert res_a.target_commits == 1

    # CP-B1: Service committed effect, socket closed -> 1 commit in worker 1, 1 commit on resume in worker 2 -> DUP
    res_b1 = runner.run_trial("S1", "G0", "CP-B1", "D0", seed=42, workdir=tmp_path / "trial_b1")
    assert res_b1.target_outcome == TargetOutcome.DUP
    assert res_b1.target_commits == 2

    # CP-B2: Hard process kill after commit -> 1 commit in worker 1, 1 commit on resume in worker 2 -> DUP
    res_b2 = runner.run_trial("S1", "G0", "CP-B2", "D0", seed=42, workdir=tmp_path / "trial_b2")
    assert res_b2.target_outcome == TargetOutcome.DUP
    assert res_b2.target_commits == 2

    # CP-C: Response received, killed before guard saves -> DUP
    res_c = runner.run_trial("S1", "G0", "CP-C", "D0", seed=42, workdir=tmp_path / "trial_c")
    assert res_c.target_outcome == TargetOutcome.DUP
    assert res_c.target_commits == 2

    # CP-D: Guard saved, killed before checkpoint -> DUP for G0
    res_d = runner.run_trial("S1", "G0", "CP-D", "D0", seed=42, workdir=tmp_path / "trial_d")
    assert res_d.target_outcome == TargetOutcome.DUP
    assert res_d.target_commits == 2


def test_runner_call4agents_prevents_dup_on_d0(tmp_path: Path):
    runner = TrialRunner(results_path=tmp_path / "results.jsonl")

    # With call4agents (G1) on D0 (identical arguments), CP-B2 resume should be deduplicated (OK or HALT_SAFE)
    res_g1_d0 = runner.run_trial(
        "S1", "G1", "CP-B2", "D0", seed=10, workdir=tmp_path / "trial_g1_d0"
    )
    assert res_g1_d0.target_outcome in (TargetOutcome.OK, TargetOutcome.HALT_SAFE)
    assert res_g1_d0.target_commits == 1


def test_runner_call4agents_leaks_on_d1_numeric_drift(tmp_path: Path):
    runner = TrialRunner(results_path=tmp_path / "results.jsonl")

    # With call4agents (G1) on D1 (numeric drift 10 -> 10.0), keying on exact args leaks a duplicate!
    res_g1_d1 = runner.run_trial(
        "S1", "G1", "CP-B2", "D1", seed=10, workdir=tmp_path / "trial_g1_d1"
    )
    assert res_g1_d1.target_outcome == TargetOutcome.DUP
    assert res_g1_d1.target_commits == 2


def test_runner_all_phase3_guards_d0_and_d1(tmp_path: Path):
    runner = TrialRunner(results_path=tmp_path / "results_phase3.jsonl")

    # G2 (agentraas default) on D0 deduplicates -> OK or HALT_SAFE
    r_g2_d0 = runner.run_trial("S1", "G2", "CP-B2", "D0", seed=20, workdir=tmp_path / "t_g2_d0")
    assert r_g2_d0.target_outcome in (TargetOutcome.OK, TargetOutcome.HALT_SAFE)
    assert r_g2_d0.target_commits == 1

    # G2 on D1 leaks duplicate -> DUP
    r_g2_d1 = runner.run_trial("S1", "G2", "CP-B2", "D1", seed=20, workdir=tmp_path / "t_g2_d1")
    assert r_g2_d1.target_outcome == TargetOutcome.DUP
    assert r_g2_d1.target_commits == 2

    # G3a (idempotent-tools default) on D0 deduplicates -> OK or HALT_SAFE
    r_g3a_d0 = runner.run_trial("S1", "G3a", "CP-B2", "D0", seed=30, workdir=tmp_path / "t_g3a_d0")
    assert r_g3a_d0.target_outcome in (TargetOutcome.OK, TargetOutcome.HALT_SAFE)

    # G3a on D1 leaks duplicate -> DUP
    r_g3a_d1 = runner.run_trial("S1", "G3a", "CP-B2", "D1", seed=30, workdir=tmp_path / "t_g3a_d1")
    assert r_g3a_d1.target_outcome == TargetOutcome.DUP

    # G5 (StepKey) on D1 survives numeric drift -> OK
    r_g5_d1 = runner.run_trial("S1", "G5", "CP-B2", "D1", seed=40, workdir=tmp_path / "t_g5_d1")
    assert r_g5_d1.target_outcome == TargetOutcome.OK
    assert r_g5_d1.target_commits == 1


def test_g5_control_action_commits_once_and_no_false_block(tmp_path: Path):
    runner = TrialRunner(results_path=tmp_path / "results_g5.jsonl")
    r_g5_d0 = runner.run_trial("S1", "G5", "CP-B2", "D0", seed=40, workdir=tmp_path / "t_g5_d0")
    assert r_g5_d0.target_outcome == TargetOutcome.OK
    assert r_g5_d0.target_commits == 1
    # Control action must execute cleanly without FALSE_BLOCK
    assert r_g5_d0.control_outcome == ControlOutcome.OK
    assert r_g5_d0.control_commits == 1


def test_intentguard_and_analyzer_survive_drift(tmp_path: Path):
    runner = TrialRunner(results_path=tmp_path / "results_g4_g7.jsonl")

    # G4 (IntentGuard) on D1 numeric drift -> OK (deduplicated)
    r_g4_d1 = runner.run_trial("S1", "G4", "CP-B2", "D1", seed=50, workdir=tmp_path / "t_g4_d1")
    assert r_g4_d1.target_outcome == TargetOutcome.OK
    assert r_g4_d1.target_commits == 1

    # G4 (IntentGuard) on D4 volatile uuid drift -> OK (deduplicated)
    r_g4_d4 = runner.run_trial("S1", "G4", "CP-B2", "D4", seed=51, workdir=tmp_path / "t_g4_d4")
    assert r_g4_d4.target_outcome == TargetOutcome.OK
    assert r_g4_d4.target_commits == 1

    # G7 (Analyzer) on D1 numeric drift -> OK
    r_g7_d1 = runner.run_trial("S1", "G7", "CP-B2", "D1", seed=52, workdir=tmp_path / "t_g7_d1")
    assert r_g7_d1.target_outcome == TargetOutcome.OK
    assert r_g7_d1.target_commits == 1

    # G4 (IntentGuard) negative controls: N1 (different amount) must execute
    r_g4_n1 = runner.run_trial("S1", "G4", "CP-B2", "N1", seed=53, workdir=tmp_path / "t_g4_n1")
    assert r_g4_n1.control_outcome == ControlOutcome.OK


def test_negative_control_n1_classification(tmp_path: Path):
    runner = TrialRunner(results_path=tmp_path / "results_neg.jsonl")

    # G5 on N1 keys only on step index, so it falsely blocks the legitimate N1 call
    res_g5 = runner.run_trial("S1", "G5", "CP-B2", "N1", seed=42, workdir=tmp_path / "g5_n1")
    assert res_g5.target_outcome == TargetOutcome.FALSE_BLOCK

    # G1 on N1 sees different amount, so it allows the call and commits once -> OK (never DUP)
    res_g1 = runner.run_trial("S1", "G1", "CP-B2", "N1", seed=42, workdir=tmp_path / "g1_n1")
    assert res_g1.target_outcome == TargetOutcome.OK


def test_g5_step_index_isolation_and_n1_n3_collision(tmp_path: Path):
    import sqlite3

    runner = TrialRunner(results_path=tmp_path / "results_g5_stepkey.jsonl")
    # 1. Verify target_step gets step_idx=0 and control_step gets step_idx=1 on D0
    wd_d0 = tmp_path / "g5_d0_keys"
    res_d0 = runner.run_trial("S1", "G5", "CP-B2", "D0", seed=40, workdir=wd_d0)
    assert res_d0.target_outcome == TargetOutcome.OK
    assert res_d0.control_outcome == ControlOutcome.OK
    assert res_d0.control_commits == 1

    with sqlite3.connect(str(wd_d0 / "stepkey_store.sqlite")) as conn:
        rows = conn.execute("SELECT step_key, status FROM step_effects ORDER BY step_key").fetchall()
    assert len(rows) == 2
    assert any(":0:charge_card" in k and st in ("claimed", "completed") for k, st in rows)
    assert any(":1:charge_card" in k and st == "completed" for k, st in rows)

    # 2. On N1, N2, N3, worker2 resets _step_counter=0 on resume so the target call
    # collides with step_idx=0 (FALSE_BLOCK), while control_step gets step_idx=1 (OK).
    for neg in ("N1", "N2", "N3"):
        wd_neg = tmp_path / f"g5_{neg}"
        res_neg = runner.run_trial("S1", "G5", "CP-B2", neg, seed=42, workdir=wd_neg)
        assert res_neg.target_outcome == TargetOutcome.FALSE_BLOCK
        assert res_neg.control_outcome == ControlOutcome.OK
        assert res_neg.control_commits == 1
        with sqlite3.connect(str(wd_neg / "stepkey_store.sqlite")) as conn:
            neg_rows = conn.execute("SELECT step_key, status FROM step_effects ORDER BY step_key").fetchall()
        assert len(neg_rows) == 2
        assert any(":0:charge_card" in k for k, _ in neg_rows)
        assert any(":1:charge_card" in k for k, _ in neg_rows)
