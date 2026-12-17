import json
from collections import Counter
from pathlib import Path

from regenbench.drift.natural_classifier import NaturalDriftClassifier


def main():
    repo_root = Path(__file__).resolve().parent.parent
    summary_dir = repo_root / "experiments" / "summary"
    v2_pairs_path = summary_dir / "mode_m_v2_pairs.jsonl"
    v3_pairs_path = summary_dir / "mode_m_v3_pairs.jsonl"

    transitions = Counter()
    total_pairs = 0
    total_changed = 0

    with open(v2_pairs_path, "r", encoding="utf-8") as f_in, open(v3_pairs_path, "w", encoding="utf-8") as f_out:
        for line in f_in:
            if not line.strip():
                continue
            total_pairs += 1
            p = json.loads(line)
            init_call = {"tool": p["initial_tool"], "args": p["initial_args"]} if p.get("initial_tool") else None
            regen_call = {"tool": p["regenerated_tool"], "args": p["regenerated_args"]} if p.get("regenerated_tool") else None

            res = NaturalDriftClassifier.classify(init_call, regen_call)
            old_class = p["primary_class"]
            new_class = res.primary_class

            if old_class != new_class:
                transitions[(old_class, new_class)] += 1
                total_changed += 1

            p["primary_class"] = res.primary_class
            p["all_classes"] = res.all_classes
            p["is_usable"] = res.is_usable
            p["is_changed"] = res.is_changed

            f_out.write(json.dumps(p) + "\n")

    print(f"Reclassified {total_pairs} pairs into {v3_pairs_path}")
    print(f"Total pairs with primary class changed: {total_changed}")
    print("\nPrimary class transitions (old -> new):")
    for (old, new), count in sorted(transitions.items()):
        print(f"  {old} -> {new}: {count}")

if __name__ == "__main__":
    main()
