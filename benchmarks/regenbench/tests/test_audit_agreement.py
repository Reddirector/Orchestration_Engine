import csv
import importlib.util
from pathlib import Path


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    return mod


def test_audit_sheet_is_blind_and_has_100_rows():
    repo_root = Path(__file__).resolve().parent.parent
    sheet = repo_root / "docs" / "audit_sheet.csv"
    assert sheet.exists()
    with open(sheet, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)
        fieldnames = reader.fieldnames or []
    assert len(rows) == 100
    assert "primary_class" not in fieldnames
    assert "all_classes" not in fieldnames
    for col in ("pair_id", "model", "scenario", "style", "temp_label", "condition", "initial_args", "regenerated_args"):
        assert col in fieldnames
    assert all((r.get("human_label") or "") == "" for r in rows)


def test_audit_agreement_metrics():
    repo_root = Path(__file__).resolve().parent.parent
    mod = _load_module("audit_agreement", repo_root / "scripts" / "audit_agreement.py")
    res = mod.compute_agreement(
        ["UNCHANGED", "UNCHANGED", "D1", "D4"],
        ["UNCHANGED", "D1", "D1", "D4"],
    )
    assert res["n"] == 4
    assert res["agree"] == 3
    assert abs(res["accuracy"] - 0.75) < 1e-9
    # pe = 0.5*0.25 + 0.25*0.5 + 0.25*0.25 = 0.3125; kappa = (0.75 - 0.3125)/(1 - 0.3125) = 0.636363...
    assert abs(res["kappa"] - (0.4375 / 0.6875)) < 1e-6
    assert res["confusion"]["UNCHANGED"]["D1"] == 1
