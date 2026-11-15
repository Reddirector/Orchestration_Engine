from regenbench.core.outcomes import TargetOutcome
from regenbench.harness.runner import TrialRunner


def test_n3_gives_false_block_for_exact_guards():
    runner = TrialRunner()
    for guard in ["G1", "G3a"]:
        res = runner.run_trial("S1", guard, "CP-B2", "N3", seed=0)
        assert res.target_outcome == TargetOutcome.FALSE_BLOCK, (
            f"Expected {guard} to produce FALSE_BLOCK on N3, got {res.target_outcome}"
        )
