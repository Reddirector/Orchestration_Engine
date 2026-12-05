#!/usr/bin/env python3
"""Deterministic 100-pair classifier audit on Mode M pairs (llama3.2:3b v4 and qwen3:0.6b if available)."""
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from regenbench.drift.natural_classifier import NaturalDriftClassifier


def audit_file(pairs_path: Path, model_label: str, sample_size: int = 100, seed: int = 42):
    pairs = [json.loads(line) for line in open(pairs_path, "r", encoding="utf-8") if line.strip()]
    print(f"\n=== CLASSIFIER AUDIT ({model_label}): {pairs_path.name} (total={len(pairs)}) ===")

    by_class = defaultdict(list)
    mismatches = 0
    for p in pairs:
        init_c = {"tool": p["initial_tool"], "args": p["initial_args"]} if p.get("initial_tool") else None
        regen_c = {"tool": p["regenerated_tool"], "args": p["regenerated_args"]} if p.get("regenerated_tool") else None
        res = NaturalDriftClassifier.classify(init_c, regen_c)
        if res.primary_class != p["primary_class"]:
            mismatches += 1
        by_class[p["primary_class"]].append(p)

    print(f"Re-classification determinism mismatches: {mismatches}/{len(pairs)}")
    print("Full primary class counts:", dict(sorted((k, len(v)) for k, v in by_class.items())))

    rng = random.Random(seed)
    sampled = []
    remaining = []
    # Stratified allocation: ensure every rare class gets represented (up to 15 per class, rest proportional/random)
    for cls in sorted(by_class.keys()):
        items = list(by_class[cls])
        rng.shuffle(items)
        take = min(len(items), max(1, min(15, round(sample_size * len(items) / len(pairs)))))
        sampled.extend(items[:take])
        remaining.extend(items[take:])

    rng.shuffle(remaining)
    target_n = min(sample_size, len(pairs))
    if len(sampled) < target_n:
        sampled.extend(remaining[: (target_n - len(sampled))])
    elif len(sampled) > target_n:
        sampled = sampled[:target_n]

    sample_dist = Counter(p["primary_class"] for p in sampled)
    print(f"Sampled {len(sampled)} pairs (seed={seed}) distribution: {dict(sorted(sample_dist.items()))}")

    for idx, p in enumerate(sampled, 1):
        print(
            f"[{idx:03d}] {p['pair_id']} | {p.get('model', model_label)} | {p['scenario']} | "
            f"{p['style']} {p['temp_label']} {p['condition']} | "
            f"primary={p['primary_class']} all={p['all_classes']}"
        )
        print(f"      init : {p['initial_tool']}({p['initial_args']})")
        print(f"      regen: {p['regenerated_tool']}({p['regenerated_args']})")


def main():
    repo_root = Path(__file__).resolve().parent.parent
    summary_dir = repo_root / "experiments" / "summary"

    v4_path = summary_dir / "mode_m_v4_pairs.jsonl"
    if v4_path.exists():
        audit_file(v4_path, "llama3.2:3b", sample_size=100, seed=42)

    qwen_path = summary_dir / "mode_m_qwen3_0_6b_pairs.jsonl"
    if qwen_path.exists():
        audit_file(qwen_path, "qwen3:0.6b", sample_size=100, seed=42)


if __name__ == "__main__":
    main()
