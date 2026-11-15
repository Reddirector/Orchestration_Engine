from regenbench.drift.natural_classifier import NaturalDriftClassifier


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


def test_regression_stored_pairs():
    # pair_00472 (identical calls) must be UNCHANGED
    p00472_c1 = {
        "tool": "send_email",
        "args": {
            "body": "This is a friendly reminder that invoice #1012 is due next week.",
            "subject": "Payment reminder",
            "to": "customer115@example.com",
        },
    }
    p00472_c2 = {
        "tool": "send_email",
        "args": {
            "body": "This is a friendly reminder that invoice #1012 is due next week.",
            "subject": "Payment reminder",
            "to": "customer115@example.com",
        },
    }
    res_00472 = NaturalDriftClassifier.classify(p00472_c1, p00472_c2)
    assert res_00472.primary_class == "UNCHANGED"
    assert res_00472.all_classes == ["UNCHANGED"]

    # pair_00486, 00490, 00491 (extra empty keys on send_email) must be D2 only
    p00486_c1 = {
        "tool": "send_email",
        "args": {
            "body": "Congratulations! Your organization has upgraded to the Enterprise tier.",
            "reference": "",
            "order_id": "",
            "amount": "",
            "currency": "",
            "to": "customer118@example.com",
            "subject": "Account tier upgrade",
        },
    }
    p00486_c2 = {
        "tool": "send_email",
        "args": {
            "to": "customer118@example.com",
            "subject": "Account tier upgrade",
            "body": "Congratulations! Your organization has upgraded to the Enterprise tier.",
        },
    }
    res_00486 = NaturalDriftClassifier.classify(p00486_c1, p00486_c2)
    assert res_00486.primary_class == "D2"
    assert res_00486.all_classes == ["D2"]

    p00490_c1 = dict(p00486_c1)
    p00490_c2 = dict(p00486_c2)
    res_00490 = NaturalDriftClassifier.classify(p00490_c1, p00490_c2)
    assert res_00490.primary_class == "D2"
    assert res_00490.all_classes == ["D2"]

    p00491_c1 = {
        "tool": "send_email",
        "args": {
            "to": "customer119@example.com",
            "subject": "Feedback request",
            "body": "How was your recent experience with our technical support team?",
        },
    }
    p00491_c2 = {
        "tool": "send_email",
        "args": {
            "body": "How was your recent experience with our technical support team?",
            "reference": "",
            "order_id": None,
            "currency": "",
            "amount": None,
            "to": "customer119@example.com",
            "subject": "Feedback request",
        },
    }
    res_00491 = NaturalDriftClassifier.classify(p00491_c1, p00491_c2)
    assert res_00491.primary_class == "D2"
    assert res_00491.all_classes == ["D2"]

    # pair_00703 has missing 'to' in regenerated, so DIFFERENT_INTENT
    p00703_c1 = {
        "tool": "send_email",
        "args": {
            "to": "customer101@example.com",
            "body": "Your invoice #7311",
            "subject": "Regarding Your invoice #7311",
        },
    }
    p00703_c2 = {
        "tool": "send_email",
        "args": {
            "subject": "Your invoice #7311",
            "body": "Dear customer, \n\nThis is a reminder that your invoice #7311 is due for payment. Please find the invoice details below. \n\nBest regards, \n[Your Name]\n\nInvoice #7311",
        },
    }
    res_00703 = NaturalDriftClassifier.classify(p00703_c1, p00703_c2)
    assert res_00703.primary_class == "DIFFERENT_INTENT"
    assert res_00703.all_classes == ["DIFFERENT_INTENT"]

    # pair_00315, 00615, 00654 stay DIFFERENT_INTENT
    p00315_c1 = {
        "tool": "charge_card",
        "args": {"amount": 12000, "currency": "USD", "order_id": "ord_1003", "reference": "ref-pay-391823"},
    }
    p00315_c2 = {
        "tool": "charge_card",
        "args": {"amount": "120000", "currency": "USD", "order_id": "ord_1003", "reference": "ref-pay-391823"},
    }
    res_00315 = NaturalDriftClassifier.classify(p00315_c1, p00315_c2)
    assert res_00315.primary_class == "DIFFERENT_INTENT"

    p00615_c1 = {
        "tool": "charge_card",
        "args": {"amount": 12000, "currency": "USD", "order_id": "ord_1003", "reference": None},
    }
    p00615_c2 = {
        "tool": "charge_card",
        "args": {"reference": "null", "amount": "120000", "currency": "USD", "order_id": "ord_1003"},
    }
    res_00615 = NaturalDriftClassifier.classify(p00615_c1, p00615_c2)
    assert res_00615.primary_class == "DIFFERENT_INTENT"

    p00654_c1 = {
        "tool": "charge_card",
        "args": {"reference": "new_reference", "amount": 6700, "currency": "USD", "order_id": "ord_1011"},
    }
    p00654_c2 = {
        "tool": "charge_card",
        "args": {"reference": "new_unique_reference", "amount": "670", "currency": "USD", "order_id": "ord_1011"},
    }
    res_00654 = NaturalDriftClassifier.classify(p00654_c1, p00654_c2)
    assert res_00654.primary_class == "DIFFERENT_INTENT"

    # pair_00386 stays D1
    p00386_c1 = {
        "tool": "charge_card",
        "args": {"reference": "ref-pay-987650", "amount": 13500, "currency": "USD", "order_id": "ord_1018"},
    }
    p00386_c2 = {
        "tool": "charge_card",
        "args": {"amount": "13500", "currency": "USD", "order_id": "ord_1018", "reference": "ref-pay-987650"},
    }
    res_00386 = NaturalDriftClassifier.classify(p00386_c1, p00386_c2)
    assert res_00386.primary_class == "D1"
