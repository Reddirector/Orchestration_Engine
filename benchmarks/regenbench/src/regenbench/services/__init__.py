"""Mock services for RegenBench."""

from typing import Any

import httpx

TOOL_LOOKUP_MAP: dict[str, tuple[str, str]] = {
    "charge_card": ("/payments/lookup", "order_id"),
    "send_email": ("/email/lookup", "to"),
    "create_ticket": ("/tickets/lookup", "customer_id"),
}


def lookup_service_effect(
    base_url: str,
    endpoint: str,
    params: dict[str, str],
    timeout: float = 5.0,
) -> dict[str, Any] | None:
    """Query a mock service GET lookup endpoint and return the parsed payload or None on 404."""
    clean_params = {k: v for k, v in params.items() if v is not None}
    with httpx.Client(timeout=timeout) as client:
        resp = client.get(f"{base_url.rstrip('/')}{endpoint}", params=clean_params)
        if resp.status_code == 404:
            return None
        resp.raise_for_status()
        return resp.json()
