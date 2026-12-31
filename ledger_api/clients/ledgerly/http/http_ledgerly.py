"""HTTP implementation of the Ledgerly client."""

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import override

from ledger_api.clients.ledgerly.protocol import LedgerlyClient


class HttpLedgerly(LedgerlyClient):
    """Calls Ledgerly over HTTP using the vendor contract."""

    def __init__(
        self,
        *,
        vendor_url: str,
        timeout_seconds: float = 5,
    ) -> None:
        self._vendor_url = vendor_url.rstrip("/")
        self._timeout_seconds = timeout_seconds

    @override
    def health(self) -> dict[str, object]:
        return self._request(
            method="GET",
            path="/health",
        )

    @override
    def list_transactions(
        self,
        *,
        limit: int,
        cursor: str | None,
    ) -> dict[str, object]:
        query: dict[str, str] = {"limit": str(limit)}
        if cursor is not None:
            query["cursor"] = cursor
        encoded = urllib.parse.urlencode(query)
        return self._request(
            method="GET",
            path=f"/v1/transactions?{encoded}",
        )

    @override
    def get_transaction(
        self,
        *,
        transaction_id: str,
    ) -> dict[str, object]:
        encoded_id = urllib.parse.quote(transaction_id, safe="")
        return self._request(
            method="GET",
            path=f"/v1/transactions/{encoded_id}",
        )

    @override
    def update_transaction(
        self,
        *,
        transaction_id: str,
        category: str | None,
        description: str | None,
        clear_category: bool,
    ) -> dict[str, object]:
        body: dict[str, object] = {}
        if clear_category:
            body["category"] = None
        elif category is not None:
            body["category"] = category
        if description is not None:
            body["description"] = description
        encoded_id = urllib.parse.quote(transaction_id, safe="")
        return self._request(
            method="PUT",
            path=f"/v1/transactions/{encoded_id}",
            body=body,
        )

    def _request(
        self,
        *,
        method: str,
        path: str,
        body: dict[str, object] | None = None,
    ) -> dict[str, object]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        headers = {"Accept": "application/json"}
        if payload is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            url=f"{self._vendor_url}{path}",
            data=payload,
            headers=headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(
                request,
                timeout=self._timeout_seconds,
            ) as response:
                raw = response.read()
        except urllib.error.HTTPError as error:
            raise RuntimeError(
                f"Ledgerly {method} {path} failed with {error.code}"
            ) from error
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise RuntimeError(
                f"Ledgerly {method} {path} is unavailable"
            ) from error
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise TypeError("Ledgerly body is not an object")
        return parsed


def provide_http_ledgerly(
    *,
    vendor_url: str,
) -> LedgerlyClient:
    """A Ledgerly client for this vendor base URL."""
    return HttpLedgerly(vendor_url=vendor_url)
