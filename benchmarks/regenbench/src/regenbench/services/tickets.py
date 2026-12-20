from typing import Any

import httpx

from regenbench.services import lookup_service_effect


class TicketsServiceClient:
    def __init__(self, base_url: str):
        self.base_url = base_url.rstrip("/")

    def create_ticket(
        self,
        customer_id: str,
        title: str,
        body: str,
        external_ref: str,
        intent_id: str,
        idempotency_key: str | None = None,
        timeout: float = 5.0,
        conflict_check: bool = False,
    ) -> dict[str, Any]:
        url = f"{self.base_url}/tickets/create"
        headers = {
            "X-Intent-Id": intent_id,
            "Content-Type": "application/json",
        }
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        if conflict_check:
            headers["X-Conflict-Check"] = "1"

        payload = {
            "customer_id": customer_id,
            "title": title,
            "body": body,
            "external_ref": external_ref,
        }

        with httpx.Client(timeout=timeout) as client:
            resp = client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()

    def lookup(
        self,
        *,
        idempotency_key: str | None = None,
        external_ref: str | None = None,
        customer_id: str | None = None,
        timeout: float = 5.0,
    ) -> dict[str, Any] | None:
        params: dict[str, str] = {}
        if idempotency_key is not None:
            params["idempotency_key"] = idempotency_key
        if external_ref is not None:
            params["external_ref"] = external_ref
        if customer_id is not None:
            params["customer_id"] = customer_id
        return lookup_service_effect(self.base_url, "/tickets/lookup", params, timeout=timeout)
