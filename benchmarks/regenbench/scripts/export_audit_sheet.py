#!/usr/bin/env python3
"""Generate blind docs/audit_sheet.csv (100 sampled Mode M pairs with NO classifier labels)."""
import csv
import json
import random
from collections import defaultdict
from pathlib import Path


def stratified_sample(pairs: list[dict], n: int, seed: int) -> list[dict]:
    rng = random.Random(seed)
    by_class: dict[str, list[dict]] = defaultdict(list)
    for p in pairs:
        by_class[p["primary_class"]].append(p)

    sampled: list[dict] = []
    remaining: list[dict] = []
    for cls in sorted(by_class.keys()):
        items = list(by_class[cls])
        rng.shuffle(items)
        take = min(len(items), max(1, min(10, round(n * len(items) / len(pairs)))))
        sampled.extend(items[:take])
        remaining.extend(items[take:])

    rng.shuffle(remaining)
    if len(sampled) < n:
        sampled.extend(remaining[: (n - len(sampled))])
    elif len(sampled) > n:
        sampled = sampled[:n]

    rng.shuffle(sampled)
    return sampled


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    summary_dir = repo_root / "experiments" / "summary"
    out_csv = repo_root / "docs" / "audit_sheet.csv"

    llama_pairs = [
        json.loads(line)
        for line in open(summary_dir / "mode_m_v4_pairs.jsonl", encoding="utf-8")
        if line.strip()
    ]
    qwen_pairs = [
        json.loads(line)
        for line in open(summary_dir / "mode_m_qwen3_0_6b_pairs.jsonl", encoding="utf-8")
        if line.strip()
    ]

    sample_llama = [(p, "llama3.2:3b") for p in stratified_sample(llama_pairs, 50, seed=42)]
    sample_qwen = [(p, "qwen3:0.6b") for p in stratified_sample(qwen_pairs, 50, seed=45)]
    combined = sample_llama + sample_qwen

    fieldnames = [
        "pair_id",
        "model",
        "scenario",
        "style",
        "temp_label",
        "condition",
        "initial_args",
        "regenerated_args",
        "human_label",
    ]
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for p, model_label in combined:
            writer.writerow(
                {
                    "pair_id": p["pair_id"],
                    "model": p.get("model", model_label),
                    "scenario": p["scenario"],
                    "style": p["style"],
                    "temp_label": p["temp_label"],
                    "condition": p["condition"],
                    "initial_args": json.dumps(p.get("initial_args"), sort_keys=True),
                    "regenerated_args": json.dumps(p.get("regenerated_args"), sort_keys=True),
                    "human_label": "",
                }
            )

    print(f"Wrote {len(combined)} blind audit pairs (50 llama3.2:3b, 50 qwen3:0.6b) -> {out_csv}")


if __name__ == "__main__":
    main()
