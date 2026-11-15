import json
from pathlib import Path
from regenbench.guards.intentguard.normalize import normalize_amount_to_minor_units


def test_normalize_amount_records_swallowed_exception(tmp_path):
    from regenbench.core.swallowed_tracker import set_workdir

    set_workdir(tmp_path)
    # Passing non-numeric string raises ValueError in float() which is swallowed
    val = normalize_amount_to_minor_units("invalid-amount")
    assert val == 0
    swallowed_file = tmp_path / "swallowed_exceptions.json"
    assert swallowed_file.exists(), "swallowed_exceptions.json was not created"
    data = json.loads(swallowed_file.read_text())
    assert "normalize_amount" in data
    assert "ValueError" in data["normalize_amount"]


def test_audit_glob_finds_forced_event(tmp_path):
    from regenbench.core.swallowed_tracker import record_swallowed

    trial_dir = tmp_path / "trial_01"
    trial_dir.mkdir()
    # Force an event
    record_swallowed("analyzer_setup_prior_calls", json.JSONDecodeError("Expecting value", "doc", 0), trial_dir)
    found_files = list(tmp_path.glob("*/swallowed_exceptions.json"))
    assert len(found_files) == 1
    content = json.loads(found_files[0].read_text())
    assert "analyzer_setup_prior_calls" in content
    assert "JSONDecodeError" in content["analyzer_setup_prior_calls"]
