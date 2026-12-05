from pathlib import Path

import idempotent_tools

from regenbench.core.outcomes import TargetOutcome
from regenbench.harness.runner import TrialRunner


def test_g3a_has_no_forwarding_api():
    # Installed idempotent-tools 0.1.1 exposes no key accessor or header helper
    assert not hasattr(idempotent_tools, "idempotency_key")
    assert not hasattr(idempotent_tools, "idempotency_headers")


def test_g1_fwd_uses_call4agents_idempotent_for_and_key_forwarding(tmp_path: Path):
    runner = TrialRunner()
    # On D0 CP-B2: call4agents(idempotent_for=...) retries in-doubt with c4a.idempotency_key() -> server dedupes -> OK
    res_d0 = runner.run_trial("S1", "G1-fwd", "CP-B2", "D0", seed=0, workdir=tmp_path / "g1fwd_d0")
    assert res_d0.target_outcome == TargetOutcome.OK
    assert res_d0.target_commits == 1
    assert res_d0.halted_for_human is False

    # On D1 seed 5 (mutated "$..." amount): exact-args key differs, so server receives a new key -> DUP
    res_d1 = runner.run_trial("S1", "G1-fwd", "CP-B2", "D1", seed=5, workdir=tmp_path / "g1fwd_d1")
    assert res_d1.target_outcome == TargetOutcome.DUP
    assert res_d1.target_commits == 2


def test_g2_fwd_uses_agentraas_local_idempotency_key_param(tmp_path: Path):
    runner = TrialRunner()
    # On CP-B1 (network ReadError triggers store.release): retry injects same ar- key -> server dedupes -> OK
    res_b1 = runner.run_trial("S1", "G2-fwd", "CP-B1", "D0", seed=0, workdir=tmp_path / "g2fwd_b1")
    assert res_b1.target_outcome == TargetOutcome.OK
    assert res_b1.target_commits == 1

    # On CP-B2 (os._exit leaves _PENDING slot): agentraas.local raises InFlightError -> HALT-SAFE
    res_b2 = runner.run_trial("S1", "G2-fwd", "CP-B2", "D0", seed=0, workdir=tmp_path / "g2fwd_b2")
    assert res_b2.target_outcome == TargetOutcome.HALT_SAFE
    assert res_b2.halted_for_human is True
