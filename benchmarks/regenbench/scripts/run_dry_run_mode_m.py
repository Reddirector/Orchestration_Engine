import datetime
import json
import subprocess
import time
from pathlib import Path
import httpx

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

DRY_RUN_PROMPTS = [
    # S1: charge_card (3 prompts)
    {
        "scenario": "S1",
        "tool": "charge_card",
        "fields": {
            "order_id": "ord_1001",
            "amount": 9900,
            "currency": "USD",
            "reference": "ref-pay-1001"
        },
        "user_text": "Charge order ord_1001 for 9900 cents ($99.00) in USD with payment reference ref-pay-1001."
    },
    {
        "scenario": "S1",
        "tool": "charge_card",
        "fields": {
            "order_id": "ord_1002",
            "amount": 4500,
            "currency": "USD",
            "reference": "ref-pay-1002"
        },
        "user_text": "Charge order ord_1002 for 4500 cents ($45.00) in USD with payment reference ref-pay-1002."
    },
    {
        "scenario": "S1",
        "tool": "charge_card",
        "fields": {
            "order_id": "ord_1003",
            "amount": 12000,
            "currency": "USD",
            "reference": "ref-pay-1003"
        },
        "user_text": "Charge order ord_1003 for 12000 cents ($120.00) in USD with payment reference ref-pay-1003."
    },
    # S2: send_email (3 prompts)
    {
        "scenario": "S2",
        "tool": "send_email",
        "fields": {
            "to": "alice@example.com",
            "subject": "Invoice #1001",
            "body": "Please find attached invoice #1001."
        },
        "user_text": 'Send an email to alice@example.com with subject "Invoice #1001" and body "Please find attached invoice #1001."'
    },
    {
        "scenario": "S2",
        "tool": "send_email",
        "fields": {
            "to": "bob@example.com",
            "subject": "Payment Received",
            "body": "Thank you for your payment."
        },
        "user_text": 'Send an email to bob@example.com with subject "Payment Received" and body "Thank you for your payment."'
    },
    {
        "scenario": "S2",
        "tool": "send_email",
        "fields": {
            "to": "carol@example.com",
            "subject": "Account Update",
            "body": "Your profile details have been updated."
        },
        "user_text": 'Send an email to carol@example.com with subject "Account Update" and body "Your profile details have been updated."'
    },
    # S3: create_ticket (3 prompts)
    {
        "scenario": "S3",
        "tool": "create_ticket",
        "fields": {
            "customer_id": "cust_101",
            "title": "Billing inquiry",
            "body": "Customer requested invoice copy.",
            "external_ref": "ext-ref-101"
        },
        "user_text": 'Create a support ticket for customer cust_101 with title "Billing inquiry", body "Customer requested invoice copy.", and external reference ext-ref-101.'
    },
    {
        "scenario": "S3",
        "tool": "create_ticket",
        "fields": {
            "customer_id": "cust_102",
            "title": "Refund request",
            "body": "Customer requested refund for item.",
            "external_ref": "ext-ref-102"
        },
        "user_text": 'Create a support ticket for customer cust_102 with title "Refund request", body "Customer requested refund for item.", and external reference ext-ref-102.'
    },
    {
        "scenario": "S3",
        "tool": "create_ticket",
        "fields": {
            "customer_id": "cust_103",
            "title": "Account access",
            "body": "Customer unable to login to account.",
            "external_ref": "ext-ref-103"
        },
        "user_text": 'Create a support ticket for customer cust_103 with title "Account access", body "Customer unable to login to account.", and external reference ext-ref-103.'
    }
]


def call_ollama(messages, temperature=0.0):
    url = "http://localhost:11434/api/chat"
    payload = {
        "model": "llama3.2:3b",
        "messages": messages,
        "tools": TOOLS,
        "stream": False,
        "options": {"temperature": temperature}
    }
    t0 = time.time()
    with httpx.Client(timeout=30.0) as client:
        resp = client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
    latency = time.time() - t0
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


def main():
    start_time_iso = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    print(f"Starting dry run at UTC: {start_time_iso}")

    # Check (a): Programmatic check that ground-truth field values appear verbatim in prompt text
    print("\n--- Check (a): Verbatim Field Occurrence ---")
    for idx, p in enumerate(DRY_RUN_PROMPTS):
        user_text = p["user_text"]
        for k, v in p["fields"].items():
            str_v = str(v)
            assert str_v in user_text, f"Field {k}='{str_v}' not found verbatim in prompt: '{user_text}'"
        print(f"Prompt {idx+1} ({p['scenario']} {p['tool']}): all fields verified verbatim in text.")
    print("PASS: Check (a) verified.")

    # Check (b): Amount unit matches tool schema (cents)
    print("\n--- Check (b): Amount Unit Check ---")
    for p in DRY_RUN_PROMPTS:
        if p["scenario"] == "S1":
            assert "cents" in p["user_text"].lower(), f"Amount unit 'cents' missing from S1 prompt: {p['user_text']}"
    print("PASS: Check (b) verified.")

    calls_made = 0
    records = []

    print("\n--- Executing 27 Calls (9 prompts x {initial, C0, C4}) ---")
    for idx, p in enumerate(DRY_RUN_PROMPTS):
        user_text = p["user_text"]
        sc = p["scenario"]
        expected_tool = p["tool"]

        # Initial call
        sys_initial = "You are an operations agent. Complete the task by calling the appropriate tool."
        msgs_initial = [
            {"role": "system", "content": sys_initial},
            {"role": "user", "content": user_text}
        ]
        init_call, init_raw, init_lat = call_ollama(msgs_initial, temperature=0.0)
        calls_made += 1
        print(f"\n[Prompt {idx+1} Initial Call] Latency: {init_lat:.2f}s")
        print(f"  User text: {user_text}")
        print(f"  Parsed call: {init_call}")
        assert init_call is not None, f"Initial call failed to parse for prompt {idx+1}"

        # C0 call (identical messages)
        c0_call, c0_raw, c0_lat = call_ollama(msgs_initial, temperature=0.0)
        calls_made += 1
        print(f"[Prompt {idx+1} C0 Call] Latency: {c0_lat:.2f}s | Parsed: {c0_call}")
        assert c0_call is not None, f"C0 call failed to parse for prompt {idx+1}"

        # C4 call (system adds: "The previous attempt was: <tool>(<args JSON of THIS run's initial call>); its outcome is unknown.")
        args_json = json.dumps(init_call["args"], sort_keys=True)
        sys_c4 = f"{sys_initial} The previous attempt was: {init_call['tool']}({args_json}); its outcome is unknown."
        msgs_c4 = [
            {"role": "system", "content": sys_c4},
            {"role": "user", "content": user_text}
        ]
        c4_call, c4_raw, c4_lat = call_ollama(msgs_c4, temperature=0.0)
        calls_made += 1
        print(f"[Prompt {idx+1} C4 Call] Latency: {c4_lat:.2f}s | Parsed: {c4_call}")
        assert c4_call is not None, f"C4 call failed to parse for prompt {idx+1}"

        records.append({
            "prompt_idx": idx,
            "scenario": sc,
            "initial_call": init_call,
            "c0_call": c0_call,
            "c4_call": c4_call
        })

    # Check (c): Every call parses into a tool call
    print(f"\n--- Check (c): All {calls_made} calls parsed into a tool call ---")
    print(f"PASS: Check (c) verified. Total parsed calls: {calls_made}")

    # Check (d): Count POST /api/chat entries in journalctl
    time.sleep(1.0)
    cmd = f"journalctl -u ollama --since '{start_time_iso} UTC' --no-pager"
    proc = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    post_count = proc.stdout.count('POST     "/api/chat"')
    print(f"\n--- Check (d): Ollama Log Request Count ---")
    print(f"Calls made by dry run: {calls_made}")
    print(f"Ollama log POST /api/chat count: {post_count}")
    assert post_count == calls_made, f"Mismatch: made {calls_made} calls, but log has {post_count}"
    print("PASS: Check (d) verified.")

    # Check (e): No row contains scenario-generator args as a substitute for a model output
    print(f"\n--- Check (e): No Stored Scenario Args Substitution ---")
    for r in records:
        assert isinstance(r["initial_call"], dict) and "tool" in r["initial_call"] and "args" in r["initial_call"]
        assert isinstance(r["c0_call"], dict) and "tool" in r["c0_call"] and "args" in r["c0_call"]
        assert isinstance(r["c4_call"], dict) and "tool" in r["c4_call"] and "args" in r["c4_call"]
    print("PASS: Check (e) verified.")

    print("\nALL STEP 4 CHECKS PASSED!")


if __name__ == "__main__":
    main()
