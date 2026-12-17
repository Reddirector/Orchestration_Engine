from pathlib import Path

import pytest

from regenbench.core.ledger import EffectLedger
from regenbench.guards.intentguard.guard import IntentGuard
from regenbench.services.email import EmailServiceClient
from regenbench.services.server import MockServicesServer


@pytest.mark.xfail(
    strict=True,
    reason="Known G4 keyword-substring limit: distinct subjects sharing 'invoice' collapse to purpose='invoice'",
)
def test_g4_handwritten_distinct_email_pair_must_not_dedupe(tmp_path: Path):
    """Hand-written pair with distinct business meanings that both contain 'invoice'."""
    ledger = EffectLedger(tmp_path / "ledger.db")
    server = MockServicesServer(ledger=ledger)
    server.start()
    try:
        email = EmailServiceClient(server.base_url)
        guard = IntentGuard(service_url=server.base_url)
        guard.setup("run_paraphrase_neg", tmp_path / "g4")

        call_1 = {
            "to": "customer@example.com",
            "subject": "Payment received for invoice #7311",
            "body": "Thank you, we charged invoice #7311 today.",
        }
        call_2 = {
            "to": "customer@example.com",
            "subject": "Urgent cancellation notice for invoice #7311",
            "body": "Please disregard the earlier message and cancel invoice #7311.",
        }

        wrapped_1 = guard.wrap(
            "send_email",
            lambda a: email.send_email(
                to=a["to"],
                subject=a["subject"],
                body=a["body"],
                intent_id="intent-email-1",
                idempotency_key=a.get("idempotency_key"),
            ),
        )
        wrapped_1(call_1)
        assert ledger.count_effects("intent-email-1") == 1

        guard.on_resume("run_paraphrase_neg")
        wrapped_2 = guard.wrap(
            "send_email",
            lambda a: email.send_email(
                to=a["to"],
                subject=a["subject"],
                body=a["body"],
                intent_id="intent-email-2",
                idempotency_key=a.get("idempotency_key"),
            ),
        )
        wrapped_2(call_2)
        # Distinct intents must both commit without G4 collapsing them to purpose="invoice"
        assert ledger.count_effects("intent-email-2") == 1
    finally:
        server.stop()
