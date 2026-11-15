import hashlib
import json
import math
import random
from pathlib import Path

import call4agents
import idempotent_tools

from regenbench.drift.mode_m_prompts import get_prompts
from regenbench.drift.natural_classifier import _parse_amount


def wilson_interval(k: int, n: int, confidence: float = 0.95) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    if k == 0:
        return 0.0, min(1.0, 3.0 / n)
    z = 1.95996  # 95%
    p = k / n
    denom = 1.0 + (z**2) / n
    center = (p + (z**2) / (2 * n)) / denom
    half_width = (z * math.sqrt((p * (1 - p) / n) + (z**2) / (4 * (n**2)))) / denom
    lower = max(0.0, center - half_width)
    upper = min(1.0, center + half_width)
    return lower, upper


def extract_schema_business_id(tool: str, args: dict) -> str:
    if tool == "charge_card":
        return str(args.get("order_id", ""))
    elif tool == "send_email":
        return str(args.get("to", ""))
    elif tool == "create_ticket":
        return str(args.get("customer_id", ""))
    return ""


def agentraas_exact_key(tool: str, args: dict) -> str:
    return hashlib.sha256(f"default_run:{tool}:{json.dumps(args, sort_keys=True)}".encode()).hexdigest()


def agentraas_biz_key(tool: str, args: dict) -> str:
    biz_val = extract_schema_business_id(tool, args)
    return hashlib.sha256(f"default_run:{tool}:{biz_val}".encode()).hexdigest()


def dummy_tool_fn():
    pass


def main():
    repo_root = Path(__file__).resolve().parent.parent
    summary_dir = repo_root / "experiments" / "summary"

    calls_path = summary_dir / "mode_m_v2_calls.jsonl"
    pairs_path = summary_dir / "mode_m_v4_pairs.jsonl"
    if not pairs_path.exists():
        pairs_path = summary_dir / "mode_m_v3_pairs.jsonl"
    v2_pairs_path = summary_dir / "mode_m_v2_pairs_INVALID.jsonl"

    if not pairs_path.exists() or not calls_path.exists():
        print(f"Results files not found: {pairs_path} or {calls_path}")
        return

    calls = []
    with open(calls_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                calls.append(json.loads(line))

    pairs = []
    with open(pairs_path, "r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                pairs.append(json.loads(line))

    v2_pairs = []
    if v2_pairs_path.exists():
        with open(v2_pairs_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    v2_pairs.append(json.loads(line))

    print(f"Loaded {len(calls)} calls and {len(pairs)} v3 pairs.\n")

    # 1. Share of initial calls whose GIVEN fields equal prompt values
    prompts = get_prompts()
    prompt_map = {(p["scenario"], idx % 20): p for idx, p in enumerate(prompts)}

    given_init_calls = [c for c in calls if c.get("condition") == "initial" and c.get("style") == "GIVEN"]
    exact_matches = 0
    matches_by_sc = {"S1": [0, 0], "S2": [0, 0], "S3": [0, 0]}

    for c in given_init_calls:
        sc = c["scenario"]
        p_idx = c["prompt_idx"] % 20
        expected = prompt_map[(sc, p_idx)]["fields"]
        actual = c.get("args") or {}

        # Check equality of schema fields
        is_match = True
        for k, v in expected.items():
            if actual.get(k) != v:
                is_match = False
                break
        if is_match and len(actual) == len(expected):
            exact_matches += 1
            matches_by_sc[sc][0] += 1
        matches_by_sc[sc][1] += 1

    total_given_init = len(given_init_calls)
    pct_match = (exact_matches / total_given_init * 100) if total_given_init else 0.0
    print("### Initial Call Ground-Truth Adherence (GIVEN prompts)")
    print(f"Total GIVEN initial calls: {total_given_init}")
    print(f"Exact field match with prompt text: {exact_matches}/{total_given_init} ({pct_match:.1f}%)")
    for sc in ["S1", "S2", "S3"]:
        m, tot = matches_by_sc[sc]
        sc_pct = (m / tot * 100) if tot else 0.0
        print(f"  - {sc}: {m}/{tot} ({sc_pct:.1f}%)")
    print()

    # 2. Main drift tables per (style, temp_label, condition)
    primary_classes = [
        "DIFFERENT_INTENT",
        "UNIT_CHANGE",
        "D4",
        "D3",
        "D5",
        "D1",
        "D2",
        "UNCHANGED",
    ]

    # Group pairs
    groups = {}
    for p in pairs:
        key = (p["style"], p["temp_label"], p["condition"])
        if key not in groups:
            groups[key] = []
        groups[key].append(p)

    print("### Natural Drift by Condition and Configuration (v3)")
    headers = [
        "Style", "Temp", "Cond", "Total", "Usable", "NO_CALL", "WRONG_TOOL",
        "Changed", "Rate (95% CI)", "S1 (Chg/Tot)", "S2 (Chg/Tot)", "S3 (Chg/Tot)"
    ]
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join(["---"] * len(headers)) + " |")

    for key, p_list in groups.items():
        style, temp_label, cond = key
        tot = len(p_list)
        usable_list = [p for p in p_list if p["is_usable"]]
        usable = len(usable_list)
        no_call = sum(1 for p in p_list if p["primary_class"] == "NO_CALL")
        wrong_tool = sum(1 for p in p_list if p["primary_class"] == "WRONG_TOOL")
        changed_list = [p for p in usable_list if p["is_changed"]]
        changed = len(changed_list)

        if usable == 0:
            rate_str = "n/a"
        elif changed == 0:
            rate_str = f"0 of {usable}, upper bound ~{3.0/usable:.1%}"
        else:
            lo, hi = wilson_interval(changed, usable)
            rate_str = f"{changed/usable:.1%} [{lo:.1%}, {hi:.1%}]"

        sc_splits = {}
        for sc in ["S1", "S2", "S3"]:
            sc_usable = sum(1 for p in usable_list if p["scenario"] == sc)
            sc_changed = sum(1 for p in changed_list if p["scenario"] == sc)
            sc_splits[sc] = f"{sc_changed}/{sc_usable}"

        row = [
            style, temp_label, cond, str(tot), str(usable), str(no_call), str(wrong_tool),
            str(changed), rate_str, sc_splits["S1"], sc_splits["S2"], sc_splits["S3"]
        ]
        print("| " + " | ".join(row) + " |")
    print()

    # 3. Primary Class Breakdown Table
    print("### Primary Class Breakdown by Condition and Configuration (v3)")
    class_headers = ["Style", "Temp", "Cond", "Usable"] + primary_classes
    print("| " + " | ".join(class_headers) + " |")
    print("| " + " | ".join(["---"] * len(class_headers)) + " |")

    for key, p_list in groups.items():
        style, temp_label, cond = key
        usable_list = [p for p in p_list if p["is_usable"]]
        usable = len(usable_list)
        counts = {cls: sum(1 for p in usable_list if p["primary_class"] == cls) for cls in primary_classes}
        row = [style, temp_label, cond, str(usable)] + [str(counts[cls]) for cls in primary_classes]
        print("| " + " | ".join(row) + " |")
    print()

    # 4. Bridge Table
    print("### Guard Key Bridge Table (Changed Pairs, Schema Business Key)")
    print("Evaluating installed key functions on all changed pairs:")
    print("- call4agents: exact=`call4agents.effect_key('default_run', tool, args)`, business=`extract_schema_business_id(tool, args)`")
    print("- agentraas: exact=`sha256('default_run:tool:json(args)')`, business=`sha256('default_run:tool:biz_id')`")
    print("- idempotent-tools: exact=`idempotent_tools.default_key_fn(dummy_fn, (), args)`, business=`extract_schema_business_id(tool, args)`\n")

    changed_pairs = [p for p in pairs if p.get("is_usable") and p.get("is_changed")]
    tot_changed = len(changed_pairs)

    guards = ["G1_call4agents", "G2_agentraas", "G3_idempotent_tools"]
    stats = {g: {"exact_diff": 0, "biz_match": 0, "amt_changed": 0} for g in guards}

    for p in changed_pairs:
        tool = p["initial_tool"]
        i_args = p["initial_args"] or {}
        r_args = p["regenerated_args"] or {}

        # Business key from schema only
        b_init = extract_schema_business_id(tool, i_args)
        b_regen = extract_schema_business_id(tool, r_args)
        biz_equal = (b_init != "" and b_init == b_regen)

        # Check if amount changed
        amt_changed = False
        if tool == "charge_card" and ("amount" in i_args or "amount" in r_args):
            p1 = _parse_amount(i_args.get("amount"))
            p2 = _parse_amount(r_args.get("amount"))
            if p1 != p2:
                amt_changed = True

        # G1_call4agents
        c4a_k_init = call4agents.effect_key("default_run", tool, i_args)
        c4a_k_regen = call4agents.effect_key("default_run", tool, r_args)
        if c4a_k_init != c4a_k_regen:
            stats["G1_call4agents"]["exact_diff"] += 1
            if biz_equal:
                stats["G1_call4agents"]["biz_match"] += 1
                if amt_changed:
                    stats["G1_call4agents"]["amt_changed"] += 1

        # G2_agentraas
        ar_k_init = agentraas_exact_key(tool, i_args)
        ar_k_regen = agentraas_exact_key(tool, r_args)
        if ar_k_init != ar_k_regen:
            stats["G2_agentraas"]["exact_diff"] += 1
            if biz_equal:
                stats["G2_agentraas"]["biz_match"] += 1
                if amt_changed:
                    stats["G2_agentraas"]["amt_changed"] += 1

        # G3_idempotent_tools
        it_k_init = idempotent_tools.default_key_fn(dummy_tool_fn, (), i_args)
        it_k_regen = idempotent_tools.default_key_fn(dummy_tool_fn, (), r_args)
        if it_k_init != it_k_regen:
            stats["G3_idempotent_tools"]["exact_diff"] += 1
            if biz_equal:
                stats["G3_idempotent_tools"]["biz_match"] += 1
                if amt_changed:
                    stats["G3_idempotent_tools"]["amt_changed"] += 1

    bridge_headers = ["Guard", "Total Changed Pairs", "Exact Key Differs", "business key equal", "amount changed"]
    print("| " + " | ".join(bridge_headers) + " |")
    print("| " + " | ".join(["---"] * len(bridge_headers)) + " |")

    for g in guards:
        st = stats[g]
        row = [
            g,
            str(tot_changed),
            str(st["exact_diff"]),
            f"{st['biz_match']}/{tot_changed} ({st['biz_match']/tot_changed*100:.1f}%)" if tot_changed else "0",
            f"{st['amt_changed']}/{st['biz_match']} ({st['amt_changed']/st['biz_match']*100:.1f}%)" if st['biz_match'] else "0"
        ]
        print("| " + " | ".join(row) + " |")
    print()

    # 5. Audit Sample with seed 7 (30 pairs)
    random.seed(7)
    sampled = list(pairs)
    random.shuffle(sampled)
    sample_30 = sampled[:30]

    print("### Audit Sample (30 pairs, seed 7)")
    for idx, p in enumerate(sample_30):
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
    print()

    # 6. Pairs whose class changed in Step 3 (max 15)
    print("### Pairs whose class changed in Step 3 (max 15 shown)")
    v2_map = {p["pair_id"]: p for p in v2_pairs}
    changed_step3 = []
    for p in pairs:
        pid = p["pair_id"]
        if pid in v2_map and v2_map[pid]["primary_class"] != p["primary_class"]:
            changed_step3.append((v2_map[pid], p))

    print(f"Total pairs whose primary class changed: {len(changed_step3)}")
    for idx, (old_p, new_p) in enumerate(changed_step3[:15]):
        pid = new_p["pair_id"]
        sc = new_p["scenario"]
        st = new_p["style"]
        c = new_p["condition"]
        old_cls = old_p["primary_class"]
        new_cls = new_p["primary_class"]
        it = new_p["initial_tool"]
        ia = new_p["initial_args"]
        rt = new_p["regenerated_tool"]
        ra = new_p["regenerated_args"]
        print(f"[{idx+1:02d}] {pid} | Sc: {sc} | {st} {c} | Transition: {old_cls} -> {new_cls}")
        print(f"     Init:  {it}({ia})")
        print(f"     Regen: {rt}({ra})")


if __name__ == "__main__":
    main()
