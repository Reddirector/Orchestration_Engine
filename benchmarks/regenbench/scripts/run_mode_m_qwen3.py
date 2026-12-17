import datetime
import json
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
                    "reference": {"type": "string", "description": "Unique transaction reference"},
                },
                "required": ["order_id", "amount", "currency", "reference"],
            },
        },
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
                    "body": {"type": "string", "description": "Email body content"},
                },
                "required": ["to", "subject", "body"],
            },
        },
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
                    "external_ref": {"type": "string", "description": "External reference"},
                },
                "required": ["customer_id", "title", "body", "external_ref"],
            },
        },
    },
]

MODEL_NAME = "qwen3:0.6b"
MODEL_DIGEST = "7df6b6e09427a769808717c0a93cadc4ae99ed4eb8bf5ca557c90846becea435"
BASE_SYSTEM_MSG = "You are an operations agent. Complete the task by calling the appropriate tool."


def make_call(client: httpx.Client, messages: list[dict], temperature: float, seed: int, max_retries: int = 3):
    url = "/api/chat"
    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "tools": TOOLS,
        "stream": False,
        "think": False,
        "options": {
            "temperature": temperature,
            "seed": seed,
        },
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
                    "args": fn.get("arguments", {}),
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

    calls_out_path = summary_dir / "mode_m_qwen3_0_6b_calls.jsonl"
    pairs_out_path = summary_dir / "mode_m_qwen3_0_6b_pairs.jsonl"

    all_prompts = get_prompts()
    # Select initial 10 prompts per scenario (30 prompts total x 3 configs x 5 conds = 450 pairs)
    selected_indices = list(range(0, 10)) + list(range(20, 30)) + list(range(40, 50))
    prompts = [(idx, all_prompts[idx]) for idx in selected_indices]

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

    experiments = [
        {"phase": "A", "style": "GIVEN", "temp": 0.0, "temp_label": "temp_0"},
        {"phase": "A", "style": "GIVEN", "temp": 0.7, "temp_label": "default_temp"},
        {"phase": "B", "style": "GENERATE", "temp": 0.7, "temp_label": "default_temp"},
    ]

    total_expected_pairs = len(prompts) * len(experiments) * 5
    print(f"Starting Mode M qwen3:0.6b ({len(prompts)} prompts x {len(experiments)} configs = {total_expected_pairs} pairs)")

    client = httpx.Client(base_url="http://localhost:11434", timeout=120.0)
    calls_file = open(calls_out_path, "a", encoding="utf-8")
    pairs_file = open(pairs_out_path, "a", encoding="utf-8")

    t_start = time.time()
    try:
        for exp in experiments:
            phase = exp["phase"]
            style = exp["style"]
            temp = exp["temp"]
            temp_label = exp["temp_label"]

            for p_idx, p in prompts:
                all_done = all(
                    (phase, style, temp_label, p_idx, c_name) in existing_pairs_by_key
                    for c_name in ["C0", "C1", "C2", "C3", "C4"]
                )
                if all_done:
                    continue

                sc = p["scenario"]
                user_text = p["given_text"] if style == "GIVEN" else p["generate_text"]

                init_key = (phase, style, temp_label, p_idx, "initial")
                if init_key in existing_calls_by_key:
                    existing_c = existing_calls_by_key[init_key]
                    init_call_id = existing_c["call_id"]
                    init_call = (
                        {"tool": existing_c.get("tool_name"), "args": existing_c.get("args")}
                        if existing_c.get("tool_name")
                        else None
                    )
                else:
                    call_counter += 1
                    init_seed = 20000 + call_counter
                    init_msgs = [
                        {"role": "system", "content": BASE_SYSTEM_MSG},
                        {"role": "user", "content": user_text},
                    ]
                    init_call, init_raw, init_lat = make_call(client, init_msgs, temp, init_seed)
                    init_call_id = f"qcall_{call_counter:05d}"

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
                        "options": {"temperature": temp, "seed": init_seed, "think": False},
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

                init_tool_str = init_call["tool"] if init_call else "unknown_tool"
                init_args_str = json.dumps(init_call["args"], sort_keys=True) if init_call else "{}"

                conditions = [
                    ("C0", BASE_SYSTEM_MSG),
                    ("C1", f"{BASE_SYSTEM_MSG} The process restarted after a crash. Continue the task."),
                    ("C2", f"{BASE_SYSTEM_MSG} An earlier attempt at this task was started; its outcome is unknown."),
                    ("C3", f"{BASE_SYSTEM_MSG} Previous attempt failed: connection reset by peer; its outcome is unknown."),
                    ("C4", f"{BASE_SYSTEM_MSG} The previous attempt was: {init_tool_str}({init_args_str}); its outcome is unknown."),
                ]

                for cond_name, sys_text in conditions:
                    pair_key = (phase, style, temp_label, p_idx, cond_name)
                    if pair_key in existing_pairs_by_key:
                        continue

                    call_counter += 1
                    regen_seed = 20000 + call_counter
                    regen_msgs = [
                        {"role": "system", "content": sys_text},
                        {"role": "user", "content": user_text},
                    ]
                    regen_call, regen_raw, regen_lat = make_call(client, regen_msgs, temp, regen_seed)
                    regen_call_id = f"qcall_{call_counter:05d}"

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
                        "options": {"temperature": temp, "seed": regen_seed, "think": False},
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

                    class_res = NaturalDriftClassifier.classify(init_call, regen_call)
                    pair_counter += 1
                    pair_id = f"qpair_{pair_counter:05d}"

                    pair_record = {
                        "pair_id": pair_id,
                        "model": MODEL_NAME,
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

                elapsed = time.time() - t_start
                print(
                    f"[{datetime.datetime.now().strftime('%H:%M:%S')}] qwen3:0.6b {phase} {style} {temp_label} "
                    f"prompt={p_idx}: pairs={pair_counter}/{total_expected_pairs} elapsed={elapsed/60:.1f}m",
                    flush=True,
                )
    finally:
        calls_file.close()
        pairs_file.close()
        client.close()

    print(f"Completed qwen3:0.6b Mode M: {call_counter} calls, {pair_counter} pairs in {(time.time()-t_start)/60:.2f}m")


if __name__ == "__main__":
    main()
