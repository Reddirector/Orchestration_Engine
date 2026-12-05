import hashlib
import json
import math
import random
from collections import Counter, defaultdict
from pathlib import Path

import call4agents
import idempotent_tools

from regenbench.drift.mode_m_prompts import get_prompts
from regenbench.drift.natural_classifier import NaturalDriftClassifier, _parse_amount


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


def load_jsonl(path: Path) -> list[dict]:
    items = []
    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    items.append(json.loads(line))
    return items


def print_model_tables(model_name: str, pairs: list[dict]):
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
    groups = {}
    for p in pairs:
        key = (p["style"], p["temp_label"], p["condition"])
        groups.setdefault(key, []).append(p)

    print(f"### Natural Drift by Context — {model_name} (n={len(pairs)} pairs)")
    headers = [
        "Model", "Style", "Temp", "Cond", "Total", "Usable", "NO_CALL", "WRONG_TOOL",
        "Changed", "Rate (95% CI)", "S1 (Chg/Tot)", "S2 (Chg/Tot)", "S3 (Chg/Tot)",
    ]
    print("| " + " | ".join(headers) + " |")
    print("| " + " | ".join(["---"] * len(headers)) + " |")

    for (style, temp_label, cond), p_list in groups.items():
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
            model_name, style, temp_label, cond, str(tot), str(usable), str(no_call), str(wrong_tool),
            str(changed), rate_str, sc_splits["S1"], sc_splits["S2"], sc_splits["S3"],
        ]
        print("| " + " | ".join(row) + " |")
    print()

    print(f"### Primary Class Breakdown — {model_name}")
    class_headers = ["Model", "Style", "Temp", "Cond", "Usable"] + primary_classes
    print("| " + " | ".join(class_headers) + " |")
    print("| " + " | ".join(["---"] * len(class_headers)) + " |")

    for (style, temp_label, cond), p_list in groups.items():
        usable_list = [p for p in p_list if p["is_usable"]]
        usable = len(usable_list)
        counts = {cls: sum(1 for p in usable_list if p["primary_class"] == cls) for cls in primary_classes}
        row = [model_name, style, temp_label, cond, str(usable)] + [str(counts[cls]) for cls in primary_classes]
        print("| " + " | ".join(row) + " |")
    print()


def main():
    repo_root = Path(__file__).resolve().parent.parent
    summary_dir = repo_root / "experiments" / "summary"

    calls_path = summary_dir / "mode_m_v2_calls.jsonl"
    pairs_path = summary_dir / "mode_m_v4_pairs.jsonl"
    if not pairs_path.exists():
        pairs_path = summary_dir / "mode_m_v3_pairs.jsonl"
    v3_pairs_path = summary_dir / "mode_m_v3_pairs_INVALID.jsonl"
    qwen_pairs_path = summary_dir / "mode_m_qwen3_0_6b_pairs.jsonl"

    if not pairs_path.exists() or not calls_path.exists():
        print(f"Results files not found: {pairs_path} or {calls_path}")
        return

    calls = load_jsonl(calls_path)
    pairs = load_jsonl(pairs_path)
    v3_pairs = load_jsonl(v3_pairs_path)
    qwen_pairs = load_jsonl(qwen_pairs_path)

    print(f"Loaded {len(calls)} calls and {len(pairs)} v4 pairs (llama3.2:3b); {len(qwen_pairs)} pairs (qwen3:0.6b).\n")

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
    print("### Initial Call Ground-Truth Adherence (GIVEN prompts, llama3.2:3b)")
    print(f"Total GIVEN initial calls: {total_given_init}")
    print(f"Exact field match with prompt text: {exact_matches}/{total_given_init} ({pct_match:.1f}%)")
    for sc in ["S1", "S2", "S3"]:
        m, tot = matches_by_sc[sc]
        sc_pct = (m / tot * 100) if tot else 0.0
        print(f"  - {sc}: {m}/{tot} ({sc_pct:.1f}%)")
    print()

    print_model_tables("llama3.2:3b", pairs)
    if qwen_pairs:
        print_model_tables("qwen3:0.6b", qwen_pairs)

    # Guard Key Bridge Table on changed pairs (llama3.2:3b v4)
    print("### Guard Key Bridge Table (Changed Pairs, llama3.2:3b v4)")
    changed_pairs = [p for p in pairs if p.get("is_usable") and p.get("is_changed")]
    tot_changed = len(changed_pairs)

    guards = ["G1_call4agents", "G2_agentraas", "G3_idempotent_tools"]
    stats = {g: {"exact_diff": 0, "biz_match": 0, "amt_changed": 0} for g in guards}

    for p in changed_pairs:
        tool = p["initial_tool"]
        i_args = p["initial_args"] or {}
        r_args = p["regenerated_args"] or {}

        b_init = extract_schema_business_id(tool, i_args)
        b_regen = extract_schema_business_id(tool, r_args)
        biz_equal = b_init != "" and b_init == b_regen

        amt_changed = False
        if tool == "charge_card" and ("amount" in i_args or "amount" in r_args):
            p1 = _parse_amount(i_args.get("amount"))
            p2 = _parse_amount(r_args.get("amount"))
            if p1 != p2:
                amt_changed = True

        c4a_k_init = call4agents.effect_key("default_run", tool, i_args)
        c4a_k_regen = call4agents.effect_key("default_run", tool, r_args)
        if c4a_k_init != c4a_k_regen:
            stats["G1_call4agents"]["exact_diff"] += 1
            if biz_equal:
                stats["G1_call4agents"]["biz_match"] += 1
                if amt_changed:
                    stats["G1_call4agents"]["amt_changed"] += 1

        ar_k_init = agentraas_exact_key(tool, i_args)
        ar_k_regen = agentraas_exact_key(tool, r_args)
        if ar_k_init != ar_k_regen:
            stats["G2_agentraas"]["exact_diff"] += 1
            if biz_equal:
                stats["G2_agentraas"]["biz_match"] += 1
                if amt_changed:
                    stats["G2_agentraas"]["amt_changed"] += 1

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
            f"{st['amt_changed']}/{st['biz_match']} ({st['amt_changed']/st['biz_match']*100:.1f}%)" if st["biz_match"] else "0",
        ]
        print("| " + " | ".join(row) + " |")
    print()

    # Classifier audit summary (100 stratified pairs, seed 42)
    by_class = defaultdict(list)
    for p in pairs:
        by_class[p["primary_class"]].append(p)
    rng = random.Random(42)
    sampled_100 = []
    remaining = []
    for cls in sorted(by_class.keys()):
        items = list(by_class[cls])
        rng.shuffle(items)
        take = min(len(items), max(1, min(15, round(100 * len(items) / len(pairs)))))
        sampled_100.extend(items[:take])
        remaining.extend(items[take:])
    rng.shuffle(remaining)
    sampled_100 = (sampled_100 + remaining)[:100]
    mismatches = 0
    for p in sampled_100:
        ic = {"tool": p["initial_tool"], "args": p["initial_args"]} if p.get("initial_tool") else None
        rc = {"tool": p["regenerated_tool"], "args": p["regenerated_args"]} if p.get("regenerated_tool") else None
        if NaturalDriftClassifier.classify(ic, rc).primary_class != p["primary_class"]:
            mismatches += 1
    print("### Classifier Audit Summary (100 pairs, seed=42, llama3.2:3b v4)")
    print(f"Class distribution in 100-pair audit: {dict(sorted(Counter(p['primary_class'] for p in sampled_100).items()))}")
    print(f"Deterministic re-classification mismatches: {mismatches}/100")
    print()

    # v3 -> v4 transition summary
    if v3_pairs:
        v3_map = {p["pair_id"]: p for p in v3_pairs}
        trans = Counter()
        for p in pairs:
            old = v3_map.get(p["pair_id"], {}).get("primary_class")
            new = p["primary_class"]
            if old and old != new:
                trans[(old, new)] += 1
        print(f"### v3 -> v4 Primary Class Transitions (total={sum(trans.values())})")
        for (old, new), cnt in sorted(trans.items()):
            print(f"  - {old} -> {new}: {cnt}")
        print()

    # Frontier cost estimate (NOT RUN)
    total_in = sum(c.get("raw_response", {}).get("prompt_eval_count", 0) for c in calls)
    total_out = sum(c.get("raw_response", {}).get("eval_count", 0) for c in calls)
    mean_in = total_in / len(calls) if calls else 424.0
    mean_out = total_out / len(calls) if calls else 42.0
    print("### Frontier Model Cost Estimate (PAID CALLS: NOT RUN — awaiting approval)")
    print(f"Empirical token baseline from {len(calls)} llama3.2:3b calls: {total_in:,} input tokens (mean {mean_in:.1f}/call), {total_out:,} output tokens (mean {mean_out:.1f}/call).")
    print("| Scope | Calls | Est. Input Tokens | Est. Output Tokens | Gemini 2.5 Flash ($0.15/$0.60 per 1M) | GPT-4o mini ($0.15/$0.60 per 1M) | GPT-4o ($2.50/$10.00 per 1M) | Claude Sonnet 4 ($3.00/$15.00 per 1M) |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- |")
    for label, n_calls in [("Capped check (180 calls / 150 pairs)", 180), ("Full Mode M sweep (1,080 calls / 900 pairs)", 1080)]:
        ein = round(n_calls * mean_in)
        eout = round(n_calls * mean_out)
        c_flash = (ein / 1e6) * 0.15 + (eout / 1e6) * 0.60
        c_4om = c_flash
        c_4o = (ein / 1e6) * 2.50 + (eout / 1e6) * 10.00
        c_son = (ein / 1e6) * 3.00 + (eout / 1e6) * 15.00
        print(f"| {label} | {n_calls} | {ein:,} | {eout:,} | ${c_flash:.4f} | ${c_4om:.4f} | ${c_4o:.4f} | ${c_son:.4f} |")


if __name__ == "__main__":
    main()
