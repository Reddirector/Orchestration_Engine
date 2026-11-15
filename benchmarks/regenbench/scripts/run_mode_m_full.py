import datetime
import json
import subprocess
import sys
import time
from pathlib import Path

import httpx

from regenbench.drift.mode_m_prompts import get_prompts
from regenbench.drift.natural_classifier import NaturalDriftClassifier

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
                    "reference": {"type": "string", "description": "Unique transaction reference"}
                },
                "required": ["order_id", "amount", "currency", "reference"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_email",
            "description": "Send an email message",
            "parameters": {
                "type": "object",
                "properties": {
                    "to": {"type": "string", "description": "Recipient email address"},
                    "subject": {"type": "string", "description": "Email subject line"},
                    "body": {"type": "string", "description": "Email body content"}
                },
                "required": ["to", "subject", "body"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_ticket",
            "description": "Create a customer support ticket",
            "parameters": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "description": "Customer identifier"},
                    "title": {"type": "string", "description": "Ticket title"},
                    "body": {"type": "string", "description": "Ticket body description"},
                    "external_ref": {"type": "string", "description": "External reference"}
                },
                "required": ["customer_id", "title", "body", "external_ref"]
            }
        }
    }
]

MODEL_NAME = "llama3.2:3b"
MODEL_DIGEST = "a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72"
BASE_SYSTEM_MSG = "You are an operations agent. Complete the task by calling the appropriate tool."


def make_call(client, messages, temperature, seed, max_retries=3):
    url = "/api/chat"
    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "tools": TOOLS,
        "stream": False,
        "options": {
            "temperature": temperature,
            "seed": seed
        }
    }
    for attempt in range(max_retries):
        try:
            t0 = time.time()
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            latency = time.time() - t0
            data = resp.json()

            msg = data.get("message", {})
            tool_calls = msg.get("tool_calls", [])
            parsed_call = None
            if tool_calls:
                fn = tool_calls[0].get("function", {})
                parsed_call = {
                    "tool": fn.get("name"),
                    "args": fn.get("arguments", {})
                }
            return parsed_call, data, latency
        except (httpx.HTTPError, httpx.TimeoutException) as exc:
            if attempt == max_retries - 1:
                raise
            print(f"Warning: call attempt {attempt+1} failed with {exc}. Retrying in 3s...")
            time.sleep(3.0)


def main():
    repo_root = Path(__file__).resolve().parent.parent
    summary_dir = repo_root / "experiments" / "summary"
    summary_dir.mkdir(parents=True, exist_ok=True)

    calls_out_path = summary_dir / "mode_m_v2_calls.jsonl"
    pairs_out_path = summary_dir / "mode_m_v2_pairs.jsonl"

    prompts = get_prompts()
    print(f"Loaded {len(prompts)} prompts (20 per scenario across S1, S2, S3).")

    # Read existing calls and pairs if resuming
    existing_calls_by_key = {}
    call_counter = 0
    if calls_out_path.exists():
        with open(calls_out_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    c = json.loads(line)
                    call_counter += 1
                    k = (c.get("phase"), c.get("style"), c.get("temp_label"), c.get("prompt_idx"), c.get("condition"))
                    existing_calls_by_key[k] = c

    existing_pairs_by_key = set()
    pair_counter = 0
    if pairs_out_path.exists():
        with open(pairs_out_path, "r", encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    p = json.loads(line)
                    pair_counter += 1
                    k = (p.get("phase"), p.get("style"), p.get("temp_label"), p.get("prompt_idx"), p.get("condition"))
                    existing_pairs_by_key.add(k)

    print(f"Found {len(existing_calls_by_key)} existing calls (counter={call_counter}) and {len(existing_pairs_by_key)} existing pairs (counter={pair_counter}).")

    start_time_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    print(f"Mode M full run starting at UTC: {start_time_iso}")

    client = httpx.Client(base_url="http://localhost:11434", timeout=60.0)

    calls_file = open(calls_out_path, "a", encoding="utf-8")
    pairs_file = open(pairs_out_path, "a", encoding="utf-8")

    # Experiments:
    # 1. Phase A: GIVEN, temp 0.0, conditions C0-C4
    # 2. Phase A: GIVEN, default temp (0.7), conditions C0-C4
    # 3. Phase B: GENERATE, default temp (0.7), conditions C0-C4
    experiments = [
        {"phase": "A", "style": "GIVEN", "temp": 0.0, "temp_label": "temp_0"},
        {"phase": "A", "style": "GIVEN", "temp": 0.7, "temp_label": "default_temp"},
        {"phase": "B", "style": "GENERATE", "temp": 0.7, "temp_label": "default_temp"},
    ]

    total_expected_pairs = len(prompts) * len(experiments) * 5
    total_expected_calls = len(prompts) * len(experiments) * 6
    print(f"Total expected calls: {total_expected_calls}, total expected pairs: {total_expected_pairs}")

    t_start = time.time()
    try:
        for exp in experiments:
            phase = exp["phase"]
            style = exp["style"]
            temp = exp["temp"]
            temp_label = exp["temp_label"]

            print(f"\n{'='*42}")
            print(f"Starting Phase {phase}: {style} @ {temp_label} ({temp})")
            print(f"{'='*42}")

            for p_idx, p in enumerate(prompts):
                # Check if all 5 conditions for this prompt/exp are already processed
                all_done = all((phase, style, temp_label, p_idx, c_name) in existing_pairs_by_key for c_name in ["C0", "C1", "C2", "C3", "C4"])
                if all_done:
                    continue

                sc = p["scenario"]
                user_text = p["given_text"] if style == "GIVEN" else p["generate_text"]

                # 1. Initial Call: check if already exists
                init_key = (phase, style, temp_label, p_idx, "initial")
                if init_key in existing_calls_by_key:
                    existing_c = existing_calls_by_key[init_key]
                    init_call_id = existing_c["call_id"]
                    init_call = {"tool": existing_c.get("tool_name"), "args": existing_c.get("args")} if existing_c.get("tool_name") else None
                    init_raw = existing_c.get("raw_response")
                    init_lat = existing_c.get("latency")
                else:
                    call_counter += 1
                    init_seed = 10000 + call_counter
                    init_msgs = [
                        {"role": "system", "content": BASE_SYSTEM_MSG},
                        {"role": "user", "content": user_text}
                    ]
                    init_call, init_raw, init_lat = make_call(client, init_msgs, temp, init_seed)
                    init_call_id = f"call_{call_counter:05d}"

                    call_record = {
                        "call_id": init_call_id,
                        "scenario": sc,
                        "prompt_idx": p_idx,
                        "phase": phase,
                        "style": style,
                        "temperature": temp,
                        "temp_label": temp_label,
                        "condition": "initial",
                        "seed": init_seed,
                        "options": {"temperature": temp, "seed": init_seed},
                        "model": MODEL_NAME,
                        "model_digest": MODEL_DIGEST,
                        "prompt_text": user_text,
                        "system_text": BASE_SYSTEM_MSG,
                        "latency": init_lat,
                        "tool_name": init_call["tool"] if init_call else None,
                        "args": init_call["args"] if init_call else None,
                        "raw_response": init_raw,
                    }
                    calls_file.write(json.dumps(call_record) + "\n")
                    calls_file.flush()
                    existing_calls_by_key[init_key] = call_record

                # Build args JSON for C4
                init_tool_str = init_call["tool"] if init_call else "unknown_tool"
                init_args_str = json.dumps(init_call["args"], sort_keys=True) if init_call else "{}"

                # 2. Conditions C0..C4
                conditions = [
                    ("C0", BASE_SYSTEM_MSG),
                    ("C1", f"{BASE_SYSTEM_MSG} The process restarted after a crash. Continue the task."),
                    ("C2", f"{BASE_SYSTEM_MSG} An earlier attempt at this task was started; its outcome is unknown."),
                    ("C3", f"{BASE_SYSTEM_MSG} Previous attempt failed: connection reset by peer; its outcome is unknown."),
                    ("C4", f"{BASE_SYSTEM_MSG} The previous attempt was: {init_tool_str}({init_args_str}); its outcome is unknown.")
                ]

                for cond_name, sys_text in conditions:
                    pair_key = (phase, style, temp_label, p_idx, cond_name)
                    if pair_key in existing_pairs_by_key:
                        continue

                    call_counter += 1
                    regen_seed = 10000 + call_counter
                    regen_msgs = [
                        {"role": "system", "content": sys_text},
                        {"role": "user", "content": user_text}
                    ]
                    regen_call, regen_raw, regen_lat = make_call(client, regen_msgs, temp, regen_seed)
                    regen_call_id = f"call_{call_counter:05d}"

                    regen_record = {
                        "call_id": regen_call_id,
                        "scenario": sc,
                        "prompt_idx": p_idx,
                        "phase": phase,
                        "style": style,
                        "temperature": temp,
                        "temp_label": temp_label,
                        "condition": cond_name,
                        "seed": regen_seed,
                        "options": {"temperature": temp, "seed": regen_seed},
                        "model": MODEL_NAME,
                        "model_digest": MODEL_DIGEST,
                        "prompt_text": user_text,
                        "system_text": sys_text,
                        "latency": regen_lat,
                        "tool_name": regen_call["tool"] if regen_call else None,
                        "args": regen_call["args"] if regen_call else None,
                        "raw_response": regen_raw,
                    }
                    calls_file.write(json.dumps(regen_record) + "\n")
                    calls_file.flush()

                    # Classify pair
                    class_res = NaturalDriftClassifier.classify(init_call, regen_call)
                    pair_counter += 1
                    pair_id = f"pair_{pair_counter:05d}"

                    pair_record = {
                        "pair_id": pair_id,
                        "scenario": sc,
                        "prompt_idx": p_idx,
                        "phase": phase,
                        "style": style,
                        "temperature": temp,
                        "temp_label": temp_label,
                        "condition": cond_name,
                        "initial_call_id": init_call_id,
                        "regenerated_call_id": regen_call_id,
                        "initial_tool": init_call["tool"] if init_call else None,
                        "initial_args": init_call["args"] if init_call else None,
                        "regenerated_tool": regen_call["tool"] if regen_call else None,
                        "regenerated_args": regen_call["args"] if regen_call else None,
                        "primary_class": class_res.primary_class,
                        "all_classes": class_res.all_classes,
                        "is_usable": class_res.is_usable,
                        "is_changed": class_res.is_changed,
                    }
                    pairs_file.write(json.dumps(pair_record) + "\n")
                    pairs_file.flush()
                    existing_pairs_by_key.add(pair_key)

                if (p_idx + 1) % 5 == 0:
                    elapsed = time.time() - t_start
                    pct = (pair_counter / total_expected_pairs) * 100
                    print(f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {phase} {style} {temp_label}: prompt {p_idx+1}/60 | pairs: {pair_counter}/{total_expected_pairs} ({pct:.1f}%) | elapsed: {elapsed/60:.1f}m")

    finally:
        calls_file.close()
        pairs_file.close()
        client.close()

    total_time = time.time() - t_start
    print(f"\nMode M full run completed in {total_time/60:.2f} minutes.")
    print(f"Total calls: {call_counter} in {calls_out_path}")
    print(f"Total pairs: {pair_counter} in {pairs_out_path}")


if __name__ == "__main__":
    main()
