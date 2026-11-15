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

BUSINESS_FIELDS = {"order_id", "to", "customer_id", "currency"}
VOLATILE_FIELDS = {"reference", "external_ref"}
FREE_TEXT_FIELDS = {"subject", "body", "title"}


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

        # Detect multiple drift classes
        detected = set()

        # 1. Check Amount (DIFFERENT_INTENT vs UNIT_CHANGE vs D1)
        amt1 = args1.get("amount")
        amt2 = args2.get("amount")
        if "amount" in args1 or "amount" in args2:
            if amt1 is None or amt2 is None:
                detected.add("DIFFERENT_INTENT")
            else:
                p1 = _parse_amount(amt1)
                p2 = _parse_amount(amt2)
                if p1 is None or p2 is None:
                    detected.add("DIFFERENT_INTENT")
                else:
                    if p1 > 0 and p2 > 0:
                        ratio = p2 / p1
                        if abs(ratio - 100.0) < 1e-4 or abs(ratio - 0.01) < 1e-6:
                            detected.add("UNIT_CHANGE")
                        elif abs(p1 - p2) > 1e-4:
                            detected.add("DIFFERENT_INTENT")
                        else:
                            # Numerical values are equal, but canonical JSON differed
                            if type(amt1) is not type(amt2) or str(amt1) != str(amt2):
                                detected.add("D1")
                    elif abs(p1 - p2) > 1e-4:
                        detected.add("DIFFERENT_INTENT")

        # 2. Check Other Business Fields (DIFFERENT_INTENT)
        for bf in ("order_id", "customer_id", "currency"):
            if bf in args1 or bf in args2:
                v1 = args1.get(bf)
                v2 = args2.get(bf)
                if v1 is None or v2 is None or str(v1).strip() != str(v2).strip():
                    detected.add("DIFFERENT_INTENT")

        # Check 'to' field: case/whitespace is D5 alias, different email is DIFFERENT_INTENT
        if "to" in args1 or "to" in args2:
            to1 = args1.get("to")
            to2 = args2.get("to")
            if to1 is None or to2 is None:
                detected.add("DIFFERENT_INTENT")
            else:
                s_to1 = str(to1).strip().lower()
                s_to2 = str(to2).strip().lower()
                if s_to1 != s_to2:
                    detected.add("DIFFERENT_INTENT")
                elif str(to1) != str(to2):
                    detected.add("D5")

        # 3. Check Volatile Fields (D4)
        for vf in VOLATILE_FIELDS:
            if vf in args1 or vf in args2:
                v1 = args1.get(vf)
                v2 = args2.get(vf)
                if v1 != v2:
                    detected.add("D4")

        # 4. Check Free Text Fields (D3)
        for ft in FREE_TEXT_FIELDS:
            if ft in args1 or ft in args2:
                v1 = str(args1.get(ft, "")).strip()
                v2 = str(args2.get(ft, "")).strip()
                if v1 != v2:
                    detected.add("D3")

        # 5. Check String Aliases (D5) across remaining string fields
        for k in set(args1.keys()) & set(args2.keys()):
            if k in FREE_TEXT_FIELDS or k == "to":
                continue
            v1, v2 = args1[k], args2[k]
            if isinstance(v1, str) and isinstance(v2, str):
                if v1 != v2 and v1.strip().lower() == v2.strip().lower():
                    detected.add("D5")

        # 6. Check Format (D1) on non-amount numeric fields
        for k in set(args1.keys()) & set(args2.keys()):
            if k == "amount":
                continue
            v1, v2 = args1[k], args2[k]
            n1 = _parse_amount(v1)
            n2 = _parse_amount(v2)
            if n1 is not None and n2 is not None and abs(n1 - n2) < 1e-6:
                if type(v1) is not type(v2) or str(v1) != str(v2):
                    detected.add("D1")

        # 7. Check Structure (D2)
        extra_keys = set(args2.keys()) - set(args1.keys())
        if extra_keys:
            detected.add("D2")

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
