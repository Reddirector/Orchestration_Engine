import hashlib
import json
import math
from pathlib import Path

import call4agents
import idempotent_tools
from regenbench.drift.mode_m_prompts import get_prompts
from regenbench.guards.call4agents_adapter import extract_business_id as c4a_extract_biz_id
from regenbench.guards.idempotent_tools_adapter import extract_business_id as it_extract_biz_id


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


def agentraas_exact_key(tool: str, args: dict) -> str:
    return hashlib.sha256(f"default_run:{tool}:{json.dumps(args, sort_keys=True)}".encode()).hexdigest()


def agentraas_biz_key(tool: str, args: dict) -> str:
    biz_fields = {k: args[k] for k in ["order_id", "to", "customer_id"] if k in args}
    return hashlib.sha256(f"default_run:{tool}:{json.dumps(biz_fields, sort_keys=True)}".encode()).hexdigest()


def dummy_tool_fn():
    pass


def main():
    repo_root = Path(__file__).resolve().parent.parent
    summary_dir = repo_root / "experiments" / "summary"

    calls_path = summary_dir / "mode_m_v2_calls.jsonl"
    pairs_path = summary_dir / "mode_m_v2_pairs.jsonl"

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

    print(f"Loaded {len(calls)} calls and {len(pairs)} pairs.\n")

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

        # Check equality of fields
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

    print("### Natural Drift by Condition and Configuration")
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
    print("### Primary Class Breakdown by Condition and Configuration")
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
    print("### Guard Key Bridge Table (Changed Pairs)")
    print("Evaluating installed key functions on all changed pairs:")
    print("- call4agents: exact=`call4agents.effect_key('default_run', tool, args)`, business=`c4a_extract_biz_id((), args)`")
    print("- agentraas: exact=`sha256('default_run:tool:json(args)')`, business=`sha256('default_run:tool:json(biz_fields)')`")
    print("- idempotent-tools: exact=`idempotent_tools.default_key_fn(dummy_fn, (), args)`, business=`it_extract_biz_id((), args)`\n")

    changed_pairs = [p for p in pairs if p.get("is_usable") and p.get("is_changed")]
    tot_changed = len(changed_pairs)

    c4a_match = 0
    c4a_exact_diff = 0
    agentraas_match = 0
    agentraas_exact_diff = 0
    it_match = 0
    it_exact_diff = 0

    for p in changed_pairs:
        tool = p["initial_tool"]
        i_args = p["initial_args"] or {}
        r_args = p["regenerated_args"] or {}

        # 1. call4agents
        c4a_k_init = call4agents.effect_key("default_run", tool, i_args)
        c4a_k_regen = call4agents.effect_key("default_run", tool, r_args)
        c4a_b_init = c4a_extract_biz_id((), i_args)
        c4a_b_regen = c4a_extract_biz_id((), r_args)
        if c4a_k_init != c4a_k_regen:
            c4a_exact_diff += 1
            if c4a_b_init == c4a_b_regen:
                c4a_match += 1

        # 2. agentraas
        ar_k_init = agentraas_exact_key(tool, i_args)
        ar_k_regen = agentraas_exact_key(tool, r_args)
        ar_b_init = agentraas_biz_key(tool, i_args)
        ar_b_regen = agentraas_biz_key(tool, r_args)
        if ar_k_init != ar_k_regen:
            agentraas_exact_diff += 1
            if ar_b_init == ar_b_regen:
                agentraas_match += 1

        # 3. idempotent-tools
        it_k_init = idempotent_tools.default_key_fn(dummy_tool_fn, (), i_args)
        it_k_regen = idempotent_tools.default_key_fn(dummy_tool_fn, (), r_args)
        it_b_init = it_extract_biz_id((), i_args)
        it_b_regen = it_extract_biz_id((), r_args)
        if it_k_init != it_k_regen:
            it_exact_diff += 1
            if it_b_init == it_b_regen:
                it_match += 1

    bridge_headers = ["Guard", "Total Changed Pairs", "Exact Key Differs", "Business Key Equals", "Protected by Business Key"]
    print("| " + " | ".join(bridge_headers) + " |")
    print("| " + " | ".join(["---"] * len(bridge_headers)) + " |")

    def format_bridge_row(name, total, diff, match):
        pct = (match / total * 100) if total else 0.0
        return [name, str(total), str(diff), str(match), f"{pct:.1f}% ({match}/{total})"]

    print("| " + " | ".join(format_bridge_row("G1_call4agents", tot_changed, c4a_exact_diff, c4a_match)) + " |")
    print("| " + " | ".join(format_bridge_row("G2_agentraas", tot_changed, agentraas_exact_diff, agentraas_match)) + " |")
    print("| " + " | ".join(format_bridge_row("G3_idempotent_tools", tot_changed, it_exact_diff, it_match)) + " |")


if __name__ == "__main__":
    main()
