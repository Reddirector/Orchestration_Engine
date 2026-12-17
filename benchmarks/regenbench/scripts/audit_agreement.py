#!/usr/bin/env python3
"""Compute accuracy, Cohen's kappa, and confusion matrix once docs/audit_sheet.csv has human_label filled."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


def compute_agreement(y_true: list[str], y_pred: list[str]) -> dict:
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have equal length")
    n = len(y_true)
    if n == 0:
        return {"n": 0, "accuracy": None, "kappa": None, "labels": [], "confusion": {}}

    labels = sorted(set(y_true) | set(y_pred))
    confusion: dict[str, dict[str, int]] = defaultdict(lambda: {lbl: 0 for lbl in labels})
    agree = 0
    c_true: Counter[str] = Counter()
    c_pred: Counter[str] = Counter()

    for t, p in zip(y_true, y_pred):
        confusion[t][p] += 1
        if t == p:
            agree += 1
        c_true[t] += 1
        c_pred[p] += 1

    po = agree / n
    pe = sum((c_true[lbl] / n) * (c_pred[lbl] / n) for lbl in labels)
    if pe >= 1.0:
        kappa = 1.0 if po == 1.0 else 0.0
    else:
        kappa = (po - pe) / (1.0 - pe)

    return {
        "n": n,
        "agree": agree,
        "accuracy": po,
        "kappa": kappa,
        "labels": labels,
        "confusion": {k: dict(v) for k, v in confusion.items()},
    }


def load_classifier_index(summary_dir: Path) -> dict[tuple[str, str], str]:
    idx: dict[tuple[str, str], str] = {}
    for fname, default_model in (
        ("mode_m_v4_pairs.jsonl", "llama3.2:3b"),
        ("mode_m_qwen3_0_6b_pairs.jsonl", "qwen3:0.6b"),
    ):
        path = summary_dir / fname
        if path.exists():
            with open(path, encoding="utf-8") as f:
                for line in f:
                    if not line.strip():
                        continue
                    rec = json.loads(line)
                    idx[(rec.get("model", default_model), rec["pair_id"])] = rec["primary_class"]
    return idx


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser()
    parser.add_argument("--sheet", type=Path, default=repo_root / "docs" / "audit_sheet.csv")
    args = parser.parse_args()

    summary_dir = repo_root / "experiments" / "summary"
    clf_idx = load_classifier_index(summary_dir)

    y_true: list[str] = []
    y_pred: list[str] = []
    total_rows = 0

    with open(args.sheet, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            total_rows += 1
            lbl = (row.get("human_label") or "").strip()
            if not lbl:
                continue
            key = (row["model"], row["pair_id"])
            if key not in clf_idx:
                raise KeyError(f"Pair not found in classifier index: {key}")
            y_true.append(lbl)
            y_pred.append(clf_idx[key])

    if not y_true:
        print(f"No filled human_label rows found (0/{total_rows} labeled). Fill human_label in {args.sheet} and re-run.")
        return

    res = compute_agreement(y_true, y_pred)
    print(f"Labeled pairs: {res['n']}/{total_rows}")
    print(f"Accuracy: {res['agree']}/{res['n']} ({res['accuracy']:.4f})")
    print(f"Cohen's kappa: {res['kappa']:.4f}")
    print("\nConfusion Matrix (rows=human_label, cols=classifier primary_class):")
    labels = res["labels"]
    print("human \\ clf\t" + "\t".join(labels))
    for hl in labels:
        counts = res["confusion"].get(hl, {})
        print(hl + "\t" + "\t".join(str(counts.get(cl, 0)) for cl in labels))


if __name__ == "__main__":
    main()
