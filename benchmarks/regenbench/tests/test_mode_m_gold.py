import json
from pathlib import Path

from regenbench.drift.natural_classifier import NaturalDriftClassifier


def test_mode_m_gold_labels():
    gold_path = Path(__file__).parent / "gold" / "mode_m_gold.jsonl"
    assert gold_path.exists(), f"Gold file missing: {gold_path}"

    with open(gold_path, "r", encoding="utf-8") as f:
        lines = [json.loads(line) for line in f if line.strip()]

    assert len(lines) == 11, f"Expected 11 gold lines, got {len(lines)}"

    failures = []
    rows = []

    for item in lines:
        gid = item["id"]
        tool = item["tool"]
        initial = item["initial"]
        regenerated = item["regenerated"]
        expected_primary = item["primary"]
        must_not = set(item.get("must_not", []))

        call1 = {"tool": tool, "args": initial} if initial is not None else None
        call2 = {"tool": tool, "args": regenerated} if regenerated is not None else None

        res = NaturalDriftClassifier.classify(call1, call2)
        actual_primary = res.primary_class
        actual_all = set(res.all_classes)

        is_fail = False
        reasons = []
        if actual_primary != expected_primary:
            is_fail = True
            reasons.append(f"primary expected {expected_primary} != actual {actual_primary}")

        forbidden_matched = actual_all & must_not
        if forbidden_matched:
            is_fail = True
            reasons.append(f"forbidden classes detected: {sorted(forbidden_matched)}")

        rows.append((gid, tool, expected_primary, actual_primary, sorted(actual_all), ", ".join(reasons) or "OK"))
        if is_fail:
            failures.append((gid, reasons))

    # Print diff table
    print("\n" + "=" * 90)
    print(f"{'ID':<6} {'Tool':<15} {'Expected':<18} {'Actual':<18} {'All Classes':<20} {'Status'}")
    print("-" * 90)
    for gid, tool, exp, act, all_c, status in rows:
        print(f"{gid:<6} {tool:<15} {exp:<18} {act:<18} {str(all_c):<20} {status}")
    print("=" * 90)

    if failures:
        msg = f"{len(failures)} gold cases failed:\n" + "\n".join(f"  {gid}: {', '.join(r)}" for gid, r in failures)
        assert False, msg
