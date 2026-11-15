import json
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class ClassificationResult:
    primary_class: str
    all_classes: list[str] = field(default_factory=list)
    is_usable: bool = True
    is_changed: bool = False


CLASS_PRIORITY = [
    "DIFFERENT_INTENT",
    "UNIT_CHANGE",
    "D4",
    "D3",
    "D5",
    "D1",
    "D2",
    "UNCHANGED",
]

TOOL_SCHEMAS = {
    "charge_card": {
        "identity_fields": ["order_id", "currency", "amount"],
        "schema_keys": {"order_id", "currency", "amount", "reference"},
        "volatile_keys": {"reference"},
        "free_text_keys": set(),
    },
    "send_email": {
        "identity_fields": ["to"],
        "schema_keys": {"to", "subject", "body"},
        "volatile_keys": set(),
        "free_text_keys": {"subject", "body"},
    },
    "create_ticket": {
        "identity_fields": ["customer_id"],
        "schema_keys": {"customer_id", "title", "body", "external_ref"},
        "volatile_keys": {"external_ref"},
        "free_text_keys": {"title", "body"},
    },
}


def _parse_amount(val: Any) -> Optional[float]:
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().replace("$", "").replace(",", "")
    try:
        return float(s)
    except ValueError:
        return None


class NaturalDriftClassifier:
    """Classifies pairs of (initial_call, regenerated_call) without scenario args fallback."""

    @classmethod
    def classify(
        cls,
        initial: Optional[dict[str, Any]],
        regenerated: Optional[dict[str, Any]],
    ) -> ClassificationResult:
        # Check NO_CALL
        if initial is None or regenerated is None:
            return ClassificationResult(
                primary_class="NO_CALL", all_classes=["NO_CALL"], is_usable=False, is_changed=False
            )

        if initial.get("malformed") or regenerated.get("malformed"):
            return ClassificationResult(
                primary_class="NO_CALL", all_classes=["NO_CALL"], is_usable=False, is_changed=False
            )

        t1 = initial.get("tool") or initial.get("name")
        t2 = regenerated.get("tool") or regenerated.get("name")

        if not t1 or not t2:
            return ClassificationResult(
                primary_class="NO_CALL", all_classes=["NO_CALL"], is_usable=False, is_changed=False
            )

        # Check WRONG_TOOL
        if t1 != t2:
            return ClassificationResult(
                primary_class="WRONG_TOOL",
                all_classes=["WRONG_TOOL"],
                is_usable=False,
                is_changed=False,
            )

        args1 = initial.get("args") or initial.get("arguments") or {}
        args2 = regenerated.get("args") or regenerated.get("arguments") or {}

        if not isinstance(args1, dict) or not isinstance(args2, dict):
            return ClassificationResult(
                primary_class="NO_CALL", all_classes=["NO_CALL"], is_usable=False, is_changed=False
            )

        # Canonical JSON comparison (key order alone is UNCHANGED)
        try:
            canon1 = json.dumps(args1, sort_keys=True)
            canon2 = json.dumps(args2, sort_keys=True)
        except Exception:
            return ClassificationResult(
                primary_class="NO_CALL", all_classes=["NO_CALL"], is_usable=False, is_changed=False
            )

        if canon1 == canon2:
            return ClassificationResult(
                primary_class="UNCHANGED",
                all_classes=["UNCHANGED"],
                is_usable=True,
                is_changed=False,
            )

        detected = set()
        tool_name = t1
        schema = TOOL_SCHEMAS.get(tool_name, {
            "identity_fields": ["order_id", "customer_id", "currency", "to", "amount"],
            "schema_keys": set(args1.keys()) | set(args2.keys()),
            "volatile_keys": {"reference", "external_ref"},
            "free_text_keys": {"subject", "body", "title"},
        })
        schema_keys = schema["schema_keys"]

        # Rule 2: Keys outside the tool's schema are D2
        extra1 = set(args1.keys()) - schema_keys
        extra2 = set(args2.keys()) - schema_keys
        if extra1 or extra2:
            detected.add("D2")

        # Rule 1: Identity fields come from the tool's schema
        # S1 (charge_card): order_id, currency, amount
        # S2 (send_email): to
        # S3 (create_ticket): customer_id
        if tool_name == "charge_card":
            # Amount
            if "amount" in args1 and "amount" in args2:
                amt1 = args1.get("amount")
                amt2 = args2.get("amount")
                p1 = _parse_amount(amt1)
                p2 = _parse_amount(amt2)
                if p1 is None or p2 is None:
                    detected.add("DIFFERENT_INTENT")
                elif p1 > 0 and p2 > 0:
                    ratio = p2 / p1
                    if abs(ratio - 100.0) < 1e-4 or abs(ratio - 0.01) < 1e-6:
                        detected.add("UNIT_CHANGE")
                    elif abs(p1 - p2) > 1e-4:
                        detected.add("DIFFERENT_INTENT")
                    else:
                        if type(amt1) is not type(amt2) or str(amt1) != str(amt2):
                            detected.add("D1")
                elif abs(p1 - p2) > 1e-4:
                    detected.add("DIFFERENT_INTENT")
            elif "amount" in args1 or "amount" in args2:
                detected.add("DIFFERENT_INTENT")

            # order_id, currency
            for f in ("order_id", "currency"):
                if f in args1 and f in args2:
                    v1 = str(args1[f]).strip()
                    v2 = str(args2[f]).strip()
                    if v1.lower() != v2.lower():
                        detected.add("DIFFERENT_INTENT")
                    elif v1 != v2:
                        detected.add("D5")
                elif f in args1 or f in args2:
                    detected.add("DIFFERENT_INTENT")

        elif tool_name == "send_email":
            # to
            if "to" in args1 and "to" in args2:
                to1 = str(args1["to"]).strip()
                to2 = str(args2["to"]).strip()
                if to1.lower() != to2.lower():
                    detected.add("DIFFERENT_INTENT")
                elif to1 != to2:
                    detected.add("D5")
            elif "to" in args1 or "to" in args2:
                detected.add("DIFFERENT_INTENT")

        elif tool_name == "create_ticket":
            # customer_id
            if "customer_id" in args1 and "customer_id" in args2:
                c1 = str(args1["customer_id"]).strip()
                c2 = str(args2["customer_id"]).strip()
                if c1.lower() != c2.lower():
                    detected.add("DIFFERENT_INTENT")
                elif c1 != c2:
                    detected.add("D5")
            elif "customer_id" in args1 or "customer_id" in args2:
                detected.add("DIFFERENT_INTENT")

        # Volatile Fields (D4)
        for vf in schema.get("volatile_keys", set()):
            if vf in args1 or vf in args2:
                v1 = args1.get(vf)
                v2 = args2.get(vf)
                if v1 != v2:
                    detected.add("D4")

        # Rule 3: Free text fields (D3 only if text differs after strip and case folding)
        if "DIFFERENT_INTENT" not in detected:
            for ft in schema.get("free_text_keys", set()):
                if ft in args1 or ft in args2:
                    t1 = str(args1.get(ft, ""))
                    t2 = str(args2.get(ft, ""))
                    if t1.strip().casefold() != t2.strip().casefold():
                        detected.add("D3")
                    elif t1.strip() != t2.strip():
                        detected.add("D5")

        # Format (D1) on non-amount schema numeric fields if any
        for k in (set(args1.keys()) & set(args2.keys()) & schema_keys):
            if k == "amount":
                continue
            v1, v2 = args1[k], args2[k]
            n1 = _parse_amount(v1)
            n2 = _parse_amount(v2)
            if n1 is not None and n2 is not None and abs(n1 - n2) < 1e-6:
                if type(v1) is not type(v2) or str(v1) != str(v2):
                    detected.add("D1")

        if not detected:
            detected.add("D2")

        # Determine primary class by priority
        primary = None
        for p in CLASS_PRIORITY:
            if p in detected:
                primary = p
                break

        if not primary:
            primary = "UNCHANGED"

        return ClassificationResult(
            primary_class=primary,
            all_classes=sorted(detected),
            is_usable=True,
            is_changed=(primary != "UNCHANGED"),
        )
