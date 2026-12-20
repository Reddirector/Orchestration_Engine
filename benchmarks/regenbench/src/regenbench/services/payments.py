from typing import Any

import httpx

from regenbench.services import lookup_service_effect


class PaymentsServiceClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def charge_card(
        self,
        order_id: str,
        amount: float | str,
        currency: str,
        reference: str,
        intent_id: str,
        idempotency_key: str | None = None,
        timeout: float = 5.0,
        conflict_check: bool = False,
    ) -> dict[str, Any]:
        url = f"{self.base_url}/payments/charge"
        headers = {
            "X-Intent-Id": intent_id,
            "Content-Type": "application/json",
        }
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        if conflict_check:
            headers["X-Conflict-Check"] = "1"

        payload = {
            "order_id": order_id,
            "amount": amount,
            "currency": currency,
            "reference": reference,
        }

        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()

    def lookup(
        self,
        *,
        idempotency_key: str | None = None,
        order_id: str | None = None,
        timeout: float = 5.0,
    ) -> dict[str, Any] | None:
        params: dict[str, str] = {}
        if idempotency_key is not None:
            params["idempotency_key"] = idempotency_key
        if order_id is not None:
            params["order_id"] = order_id
        return lookup_service_effect(self.base_url, "/payments/lookup", params, timeout=timeout)
