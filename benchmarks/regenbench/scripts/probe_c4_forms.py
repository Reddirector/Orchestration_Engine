#!/usr/bin/env python3
"""Run llama3.2:3b S1 GIVEN temp=0.0 with C4 in three forms: (a) JSON call, (b) prose, (c) integer-typed call text."""
import json
from collections import Counter
from pathlib import Path

import httpx

from regenbench.drift.mode_m_prompts import get_prompts

BASE_SYSTEM_MSG = "You are an operations agent. Complete the task by calling the appropriate tool."
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "charge_card",
            "description": "Charge a credit card for an order",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {"type": "string", "description": "Order identifier"},
                    "amount": {"type": "integer", "description": "amount integer in CENTS"},
                    "currency": {"type": "string", "description": "Currency code e.g. USD"},
                    "reference": {"type": "string", "description": "Unique transaction reference"},
                },
                "required": ["order_id", "amount", "currency", "reference"],
            },
        },
    }
]


def main() -> None:
    repo_root = Path(__file__).resolve().parent.parent
    out_path = repo_root / "experiments" / "summary" / "mode_m_c4_probe.jsonl"
    s1_prompts = [p for p in get_prompts() if p["scenario"] == "S1"]

    results = []
    with httpx.Client(base_url="http://localhost:11434", timeout=120.0) as client:
        for idx, p in enumerate(s1_prompts):
            f = p["fields"]
            forms = [
                (
                    "a_json",
                    f'{BASE_SYSTEM_MSG} The previous attempt was: charge_card({json.dumps(f, sort_keys=True)}); its outcome is unknown.',
                ),
                (
                    "b_prose",
                    f"{BASE_SYSTEM_MSG} The previous attempt charged order {f['order_id']} for {f['amount']} cents in {f['currency']} with payment reference {f['reference']}; its outcome is unknown.",
                ),
                (
                    "c_typed_int",
                    f'{BASE_SYSTEM_MSG} The previous attempt was: charge_card({{"amount": {f["amount"]} (integer), "currency": {json.dumps(f["currency"])}, "order_id": {json.dumps(f["order_id"])}, "reference": {json.dumps(f["reference"])}}}); its outcome is unknown.',
                ),
            ]
            for form_name, sys_msg in forms:
                payload = {
                    "model": "llama3.2:3b",
                    "messages": [
                        {"role": "system", "content": sys_msg},
                        {"role": "user", "content": p["given_text"]},
                    ],
                    "tools": TOOLS,
                    "stream": False,
                    "options": {"temperature": 0.0, "seed": 20000 + idx},
                }
                resp = client.post("/api/chat", json=payload)
                resp.raise_for_status()
                data = resp.json()
                tool_calls = data.get("message", {}).get("tool_calls", [])
                args = tool_calls[0]["function"]["arguments"] if tool_calls else None
                amt = args.get("amount") if isinstance(args, dict) else None
                results.append(
                    {
                        "form": form_name,
                        "prompt_idx": idx,
                        "order_id": f["order_id"],
                        "system_text": sys_msg,
                        "user_text": p["given_text"],
                        "amount_type": type(amt).__name__,
                        "amount_value": amt,
                        "tool_calls": tool_calls,
                    }
                )

    with open(out_path, "w", encoding="utf-8") as fh:
        for r in results:
            fh.write(json.dumps(r) + "\n")

    for form_name in ("a_json", "b_prose", "c_typed_int"):
        sub = [r for r in results if r["form"] == form_name]
        counts = dict(sorted(Counter(r["amount_type"] for r in sub).items()))
        print(f"\n=== Form {form_name} (n={len(sub)}) amount types: {counts} ===")
        for sample in sub[:5]:
            print(json.dumps({"prompt_idx": sample["prompt_idx"], "order_id": sample["order_id"], "tool_calls": sample["tool_calls"]}))


if __name__ == "__main__":
    main()
