import json
from pathlib import Path
from regenbench.harness.runner import TrialRunner


def test_worker2_exception_recorded_when_guard_raises(tmp_path):
    runner = TrialRunner()
    # G1 at CP-B2 D0 raises EffectInDoubt
    workdir_g1 = tmp_path / "trial_workdir_g1"
    runner.run_trial("S1", "G1", "CP-B2", "D0", seed=0, workdir=workdir_g1)
    exc_file_g1 = workdir_g1 / "worker2_exception.json"
    assert exc_file_g1.exists(), f"{exc_file_g1} was not written by worker 2"
    data_g1 = json.loads(exc_file_g1.read_text())
    assert data_g1.get("exception_class") == "EffectInDoubt"

    # G3a at CP-B2 D0 raises DuplicateInFlightError
    workdir_g3 = tmp_path / "trial_workdir_g3"
    runner.run_trial("S1", "G3a", "CP-B2", "D0", seed=0, workdir=workdir_g3)
    exc_file_g3 = workdir_g3 / "worker2_exception.json"
    assert exc_file_g3.exists(), f"{exc_file_g3} was not written by worker 2"
    data_g3 = json.loads(exc_file_g3.read_text())
    assert data_g3.get("exception_class") == "DuplicateInFlightError"
