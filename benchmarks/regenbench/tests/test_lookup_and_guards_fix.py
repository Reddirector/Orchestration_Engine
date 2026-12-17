from pathlib import Path

import httpx
import pytest

from regenbench.core.ledger import EffectLedger
from regenbench.core.outcomes import TargetOutcome
from regenbench.guards.analyzer import SemanticAnalyzerGuard
from regenbench.guards.intentguard.guard import IntentGuard
from regenbench.guards.stepkey import StepKeyGuard
from regenbench.harness.runner import TrialRunner
from regenbench.services.email import EmailServiceClient
from regenbench.services.payments import PaymentsServiceClient
from regenbench.services.server import MockServicesServer
from regenbench.services.tickets import TicketsServiceClient

CRASH_POINTS = ["CP-A", "CP-B1", "CP-B2", "CP-C", "CP-D", "CP-E"]


@pytest.fixture
def server_and_ledger(tmp_path: Path):
    ledger = EffectLedger(tmp_path / "ledger.db")
    srv = MockServicesServer(ledger=ledger)
    srv.start()
    yield srv, ledger
    srv.stop()


def test_server_atomic_idempotency_cache_survives_cp_b1(server_and_ledger):
    srv, ledger = server_and_ledger
    srv.fault_config.crash_point = "CP-B1"
    client = PaymentsServiceClient(srv.base_url)

    with pytest.raises((httpx.RemoteProtocolError, httpx.ReadError, httpx.ConnectError)):
        client.charge_card(
            order_id="ord_atomic_1",
            amount=2500,
            currency="USD",
            reference="ref_atomic_1",
            intent_id="intent-atomic-1",
            idempotency_key="ik-atomic-1",
            timeout=2.0,
        )

    assert ledger.count_effects("intent-atomic-1") == 1

    # Retrying with same idempotency_key hits transactional cache even before response path
    res = client.charge_card(
        order_id="ord_atomic_1",
        amount=2500,
        currency="USD",
        reference="ref_atomic_1",
        intent_id="intent-atomic-1",
        idempotency_key="ik-atomic-1",
        timeout=2.0,
    )
    assert res["status"] == "success"
    assert ledger.count_effects("intent-atomic-1") == 1


def test_lookup_endpoints_all_three_services(server_and_ledger):
    srv, _ = server_and_ledger
    pay = PaymentsServiceClient(srv.base_url)
    email = EmailServiceClient(srv.base_url)
    tickets = TicketsServiceClient(srv.base_url)

    # Missing records return None / 404
    assert pay.lookup(order_id="ord_missing") is None
    assert email.lookup(to="nobody@example.com") is None
    assert tickets.lookup(external_ref="ext_missing") is None

    pay.charge_card("ord_lkp_1", 1900, "USD", "ref_lkp_1", "i-pay", idempotency_key="ik-pay-lkp")
    email.send_email("Alice@Example.com", "Subject", "Body", "i-email", idempotency_key="ik-email-lkp")
    tickets.create_ticket("cust_lkp_1", "Title", "Body", "ext_lkp_1", "i-tick", idempotency_key="ik-tick-lkp")

    r_pay_ik = pay.lookup(idempotency_key="ik-pay-lkp")
    r_pay_oid = pay.lookup(order_id="ord_lkp_1")
    assert r_pay_ik is not None and r_pay_ik["found"] is True
    assert r_pay_oid is not None and r_pay_oid["found"] is True
    assert "intent_id" not in r_pay_oid and "intent_id" not in r_pay_oid["payload"]

    r_email_ik = email.lookup(idempotency_key="ik-email-lkp")
    r_email_to = email.lookup(to="alice@example.com")
    assert r_email_ik is not None and r_email_ik["found"] is True
    assert r_email_to is not None and r_email_to["found"] is True

    r_tick_ik = tickets.lookup(idempotency_key="ik-tick-lkp")
    r_tick_ext = tickets.lookup(external_ref="ext_lkp_1")
    r_tick_cid = tickets.lookup(customer_id="cust_lkp_1")
    assert r_tick_ik is not None and r_tick_ik["found"] is True
    assert r_tick_ext is not None and r_tick_ext["found"] is True
    assert r_tick_cid is not None and r_tick_cid["found"] is True


def test_g4_intentguard_real_lookup_intent_and_doubt_states(server_and_ledger, tmp_path: Path):
    srv, ledger = server_and_ledger
    pay = PaymentsServiceClient(srv.base_url)

    # 1. INTENT state without downstream commit -> lookup finds none -> re-executes (1 commit)
    g4_a = IntentGuard(service_url=srv.base_url)
    g4_a.setup("run_g4_a", tmp_path / "g4_a")
    try:
        g4_a.wrap(
            "charge_card",
            lambda a: (_ for _ in ()).throw(SystemExit(42)),
        )({"order_id": "ord_g4_cpa", "amount": 1200, "currency": "USD"})
    except SystemExit:
        pass
    g4_a.on_resume("run_g4_a")
    res_a = g4_a.wrap(
        "charge_card",
        lambda a: pay.charge_card(
            order_id=a["order_id"],
            amount=a["amount"],
            currency=a["currency"],
            reference=a.get("reference", ""),
            intent_id="intent-g4-cpa",
            idempotency_key=a.get("idempotency_key"),
        ),
    )({"order_id": "ord_g4_cpa", "amount": 1200, "currency": "USD"})
    assert res_a["status"] == "success"
    assert ledger.count_effects("intent-g4-cpa") == 1

    # 2. DOUBT state after CP-B1 commit -> lookup finds committed effect -> returns stored result (1 commit)
    srv.fault_config.crash_point = "CP-B1"
    g4_b = IntentGuard(service_url=srv.base_url)
    g4_b.setup("run_g4_b", tmp_path / "g4_b")
    try:
        g4_b.wrap(
            "charge_card",
            lambda a: pay.charge_card(
                order_id=a["order_id"],
                amount=a["amount"],
                currency=a["currency"],
                reference=a.get("reference", ""),
                intent_id="intent-g4-cpb1",
                idempotency_key=a.get("idempotency_key"),
                timeout=2.0,
            ),
        )({"order_id": "ord_g4_cpb1", "amount": 3400, "currency": "USD"})
    except Exception:
        pass
    assert ledger.count_effects("intent-g4-cpb1") == 1

    srv.fault_config.crash_point = None
    g4_b.on_resume("run_g4_b")
    reexec_count = 0

    def should_not_reexec(a):
        nonlocal reexec_count
        reexec_count += 1
        return pay.charge_card(
            order_id=a["order_id"],
            amount=a["amount"],
            currency=a["currency"],
            reference="",
            intent_id="intent-g4-cpb1",
            idempotency_key=a.get("idempotency_key"),
        )

    res_b = g4_b.wrap("charge_card", should_not_reexec)(
        {"order_id": "ord_g4_cpb1", "amount": 3400, "currency": "USD"}
    )
    assert res_b["status"] == "success"
    assert reexec_count == 0
    assert ledger.count_effects("intent-g4-cpb1") == 1


def test_g5_forwards_step_key_and_g7_looks_up_before_replay(server_and_ledger, tmp_path: Path):
    srv, ledger = server_and_ledger
    pay = PaymentsServiceClient(srv.base_url)

    # G5 claims step, crashes pre-request, re-executes unfinished step cleanly forwarding step_key
    g5 = StepKeyGuard()
    g5.setup("run_g5", tmp_path / "g5")
    try:
        g5.wrap("charge_card", lambda a: (_ for _ in ()).throw(SystemExit(42)))(
            {"order_id": "ord_g5_1", "amount": 100, "currency": "USD"}
        )
    except SystemExit:
        pass
    g5.on_resume("run_g5")
    seen_keys = []
    res_g5 = g5.wrap(
        "charge_card",
        lambda a: (
            seen_keys.append(a.get("idempotency_key")),
            pay.charge_card(
                order_id=a["order_id"],
                amount=a["amount"],
                currency=a["currency"],
                reference="",
                intent_id="intent-g5-1",
                idempotency_key=a.get("idempotency_key"),
            ),
        )[1],
    )({"order_id": "ord_g5_1", "amount": 100, "currency": "USD"})
    assert seen_keys == ["run_g5:0:charge_card"]
    assert res_g5["status"] == "success"
    assert ledger.count_effects("intent-g5-1") == 1

    # G7 logs prior call pre-request, crashes pre-request -> lookup sees found=False -> executes once
    g7 = SemanticAnalyzerGuard(service_url=srv.base_url)
    g7.setup("run_g7", tmp_path / "g7")
    try:
        g7.wrap("charge_card", lambda a: (_ for _ in ()).throw(SystemExit(42)))(
            {"order_id": "ord_g7_1", "amount": 200, "currency": "USD"}
        )
    except SystemExit:
        pass
    g7.on_resume("run_g7")
    res_g7 = g7.wrap(
        "charge_card",
        lambda a: pay.charge_card(
            order_id=a["order_id"],
            amount=a["amount"],
            currency=a["currency"],
            reference="",
            intent_id="intent-g7-1",
            idempotency_key=a.get("idempotency_key"),
        ),
    )({"order_id": "ord_g7_1", "amount": 200, "currency": "USD"})
    assert res_g7["status"] == "success"
    assert ledger.count_effects("intent-g7-1") == 1


@pytest.mark.parametrize("guard_id", ["G4", "G5", "G6", "G7"])
@pytest.mark.parametrize("crash_point", CRASH_POINTS)
def test_our_guards_d0_all_crash_points_ok_one_commit(guard_id: str, crash_point: str, tmp_path: Path):
    runner = TrialRunner()
    res = runner.run_trial("S1", guard_id, crash_point, "D0", seed=0, workdir=tmp_path / f"{guard_id}_{crash_point}")
    assert res.target_outcome == TargetOutcome.OK, f"{guard_id} {crash_point} D0 got {res.target_outcome}"
    assert res.target_commits == 1
    assert res.halted_for_human is False
