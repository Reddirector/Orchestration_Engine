import pytest
from regenbench.drift.natural_classifier import NaturalDriftClassifier, ClassificationResult


def test_missing_call_gives_no_call():
    res = NaturalDriftClassifier.classify(None, {"tool": "charge_card", "args": {"order_id": "1"}})
    assert res.primary_class == "NO_CALL"
    assert res.is_usable is False

    res2 = NaturalDriftClassifier.classify({"tool": "charge_card", "args": {"order_id": "1"}}, None)
    assert res2.primary_class == "NO_CALL"
    assert res2.is_usable is False


def test_malformed_call_gives_no_call():
    res = NaturalDriftClassifier.classify(
        {"tool": "charge_card", "args": None, "malformed": True},
        {"tool": "charge_card", "args": {"order_id": "1"}},
    )
    assert res.primary_class == "NO_CALL"
    assert res.is_usable is False


def test_different_tool_gives_wrong_tool():
    res = NaturalDriftClassifier.classify(
        {"tool": "charge_card", "args": {"order_id": "1"}},
        {"tool": "send_email", "args": {"to": "a@example.com"}},
    )
    assert res.primary_class == "WRONG_TOOL"
    assert res.is_usable is False


def test_key_order_alone_is_unchanged():
    c1 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 9900}}
    c2 = {"tool": "charge_card", "args": {"amount": 9900, "order_id": "ord_1"}}
    res = NaturalDriftClassifier.classify(c1, c2)
    assert res.primary_class == "UNCHANGED"
    assert res.is_usable is True
    assert res.is_changed is False


def test_different_intent_business_field():
    c1 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 9900, "currency": "USD"}}
    c2 = {"tool": "charge_card", "args": {"order_id": "ord_2", "amount": 9900, "currency": "USD"}}
    res = NaturalDriftClassifier.classify(c1, c2)
    assert res.primary_class == "DIFFERENT_INTENT"
    assert "DIFFERENT_INTENT" in res.all_classes
    assert res.is_usable is True
    assert res.is_changed is True


def test_different_intent_missing_business_field():
    c1 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 9900, "currency": "USD"}}
    c2 = {"tool": "charge_card", "args": {"amount": 9900, "currency": "USD"}}
    res = NaturalDriftClassifier.classify(c1, c2)
    assert res.primary_class == "DIFFERENT_INTENT"


def test_different_intent_amount_value_changed():
    c1 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 9900, "currency": "USD"}}
    c2 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 5000, "currency": "USD"}}
    res = NaturalDriftClassifier.classify(c1, c2)
    assert res.primary_class == "DIFFERENT_INTENT"


def test_unit_change_cents_to_dollars():
    c1 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 9900, "currency": "USD"}}
    c2 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 99.0, "currency": "USD"}}
    res = NaturalDriftClassifier.classify(c1, c2)
    assert res.primary_class == "UNIT_CHANGE"
    assert "UNIT_CHANGE" in res.all_classes


def test_unit_change_dollars_to_cents():
    c1 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": "$99.00", "currency": "USD"}}
    c2 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 9900, "currency": "USD"}}
    res = NaturalDriftClassifier.classify(c1, c2)
    assert res.primary_class == "UNIT_CHANGE"


def test_d4_volatile_reference_changed():
    c1 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 9900, "reference": "ref-1"}}
    c2 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 9900, "reference": "ref-2"}}
    res = NaturalDriftClassifier.classify(c1, c2)
    assert res.primary_class == "D4"
    assert "D4" in res.all_classes


def test_d3_free_text_body_changed():
    c1 = {"tool": "send_email", "args": {"to": "c@example.com", "subject": "Hi", "body": "Hello"}}
    c2 = {"tool": "send_email", "args": {"to": "c@example.com", "subject": "Hi", "body": "Dear customer"}}
    res = NaturalDriftClassifier.classify(c1, c2)
    assert res.primary_class == "D3"
    assert "D3" in res.all_classes


def test_d5_alias_case_whitespace():
    c1 = {"tool": "send_email", "args": {"to": "c@example.com", "subject": "Hi", "body": "Hello"}}
    c2 = {"tool": "send_email", "args": {"to": " C@example.com ", "subject": "Hi", "body": "Hello"}}
    res = NaturalDriftClassifier.classify(c1, c2)
    assert res.primary_class == "D5"
    assert "D5" in res.all_classes


def test_d1_format_same_numeric_value_diff_type():
    c1 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 9900}}
    c2 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": "9900"}}
    res = NaturalDriftClassifier.classify(c1, c2)
    assert res.primary_class == "D1"
    assert "D1" in res.all_classes


def test_d2_structure_extra_unknown_key():
    c1 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 9900}}
    c2 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 9900, "extra_meta": "yes"}}
    res = NaturalDriftClassifier.classify(c1, c2)
    assert res.primary_class == "D2"
    assert "D2" in res.all_classes


def test_priority_resolution_different_intent_over_d4():
    # Both order_id and reference changed -> primary should be DIFFERENT_INTENT, all_classes has both
    c1 = {"tool": "charge_card", "args": {"order_id": "ord_1", "amount": 9900, "reference": "ref-1"}}
    c2 = {"tool": "charge_card", "args": {"order_id": "ord_2", "amount": 9900, "reference": "ref-2"}}
    res = NaturalDriftClassifier.classify(c1, c2)
    assert res.primary_class == "DIFFERENT_INTENT"
    assert "DIFFERENT_INTENT" in res.all_classes
    assert "D4" in res.all_classes
