import json
import random
from collections import defaultdict
from pathlib import Path


def main():
    repo_root = Path(__file__).resolve().parent.parent
    pairs_path = repo_root / "experiments" / "summary" / "mode_m_v2_pairs.jsonl"

    pairs = []
    with open(pairs_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                pairs.append(json.loads(line))

    random.seed(42)

    by_class = defaultdict(list)
    for p in pairs:
        by_class[p["primary_class"]].append(p)

    print("=== Primary class distributions ===")
    for cls, lst in sorted(by_class.items()):
        print(f"{cls}: {len(lst)}")

    sampled = []
    remaining = []
    for cls in sorted(by_class.keys()):
        lst = list(by_class[cls])
        random.shuffle(lst)
        sample_cls = lst[:5]
        sampled.extend(sample_cls)
        remaining.extend(lst[5:])

    random.shuffle(remaining)
    if len(sampled) < 30:
        sampled.extend(remaining[:(30 - len(sampled))])
    else:
        sampled = sampled[:30]

    print(f"\n=== Sampled {len(sampled)} pairs (seed=42) ===")
    for idx, p in enumerate(sampled):
        pid = p["pair_id"]
        sc = p["scenario"]
        st = p["style"]
        c = p["condition"]
        prim = p["primary_class"]
        all_c = p["all_classes"]
        it = p["initial_tool"]
        ia = p["initial_args"]
        rt = p["regenerated_tool"]
        ra = p["regenerated_args"]
        print(f"[{idx+1:02d}] Pair ID: {pid} | Sc: {sc} | Style: {st} | Cond: {c} | Primary: {prim} | All: {all_c}")
        print(f"     Init:  {it}({ia})")
        print(f"     Regen: {rt}({ra})")

    print("\n=== Up to 10 pairs for DIFFERENT_INTENT ===")
    diff_intent_list = by_class["DIFFERENT_INTENT"]
    for idx, p in enumerate(diff_intent_list[:10]):
        pid = p["pair_id"]
        sc = p["scenario"]
        st = p["style"]
        c = p["condition"]
        it = p["initial_tool"]
        ia = p["initial_args"]
        rt = p["regenerated_tool"]
        ra = p["regenerated_args"]
        print(f"[{idx+1:02d}] Pair ID: {pid} | Sc: {sc} | Style: {st} | Cond: {c}")
        print(f"     Init:  {it}({ia})")
        print(f"     Regen: {rt}({ra})")

    print("\n=== Up to 10 pairs for UNIT_CHANGE ===")
    unit_change_list = by_class["UNIT_CHANGE"]
    print(f"Count of UNIT_CHANGE pairs: {len(unit_change_list)}")
    for idx, p in enumerate(unit_change_list[:10]):
        pid = p["pair_id"]
        sc = p["scenario"]
        st = p["style"]
        c = p["condition"]
        it = p["initial_tool"]
        ia = p["initial_args"]
        rt = p["regenerated_tool"]
        ra = p["regenerated_args"]
        print(f"[{idx+1:02d}] Pair ID: {pid} | Sc: {sc} | Style: {st} | Cond: {c}")
        print(f"     Init:  {it}({ia})")
        print(f"     Regen: {rt}({ra})")

if __name__ == "__main__":
    main()
