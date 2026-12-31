"""HTTP implementation of the ledger API client."""

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import override

from agents_platform.clients.ledger_api.protocol import LedgerApi


class HttpLedgerApi(LedgerApi):
    """Calls the ledger Django process over HTTP."""

    def __init__(
        self,
        *,
        ledger_api_url: str,
        timeout_seconds: float = 30,
    ) -> None:
        self._ledger_api_url = ledger_api_url.rstrip("/")
        self._timeout_seconds = timeout_seconds

    @override
    def list_transactions(
        self,
        *,
        limit: int,
        cursor: str | None,
        categories: list[str],
        include_uncategorized: bool,
        posted_from: str | None,
        posted_to: str | None,
        account_id: str | None,
        status: str | None,
    ) -> dict[str, object]:
        query: list[tuple[str, str]] = [("limit", str(limit))]
        if cursor is not None:
            query.append(("cursor", cursor))
        for category in categories:
            query.append(("category", category))
        if include_uncategorized:
            query.append(("category", "uncategorized"))
        if posted_from is not None:
            query.append(("posted_from", posted_from))
        if posted_to is not None:
            query.append(("posted_to", posted_to))
        if account_id is not None:
            query.append(("account_id", account_id))
        if status is not None:
            query.append(("status", status))
        encoded = urllib.parse.urlencode(query)
        return self._request(method="GET", path=f"/api/transactions?{encoded}")

    @override
    def month_summary(self, *, month: str) -> dict[str, object]:
        encoded = urllib.parse.urlencode({"month": month})
        return self._request(method="GET", path=f"/api/summary?{encoded}")

    @override
    def safe_to_spend(self, *, month: str) -> dict[str, object]:
        encoded = urllib.parse.urlencode({"month": month})
        return self._request(method="GET", path=f"/api/safe-to-spend?{encoded}")

    @override
    def recategorize(
        self,
        *,
        transaction_id: str,
        category: str | None,
    ) -> dict[str, object]:
        encoded_id = urllib.parse.quote(transaction_id, safe="")
        return self._request(
            method="PATCH",
            path=f"/api/transactions/{encoded_id}",
            body={"category": category},
        )

    @override
    def set_business_purpose(
        self,
        *,
        transaction_id: str,
        business_purpose: str,
    ) -> dict[str, object]:
        encoded_id = urllib.parse.quote(transaction_id, safe="")
        return self._request(
            method="PATCH",
            path=f"/api/transactions/{encoded_id}/purpose",
            body={"business_purpose": business_purpose},
        )

    def _request(
        self,
        *,
        method: str,
        path: str,
        body: dict[str, object] | None = None,
    ) -> dict[str, object]:
        payload = None if body is None else json.dumps(body).encode("utf-8")
        headers = {
            "Accept": "application/json",
            # Django rejects Host values with underscores, and the Compose
            # service name ledger_api is not a valid HTTP host.
            "Host": "localhost:8000",
        }
        if payload is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            url=f"{self._ledger_api_url}{path}",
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
            detail = error.read().decode("utf-8", errors="replace")
            raise RuntimeError(
                f"ledger API {method} {path} failed with {error.code}: {detail}"
            ) from error
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            raise RuntimeError(
                f"ledger API {method} {path} is unavailable"
            ) from error
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise TypeError("ledger API body is not an object")
        return parsed


def provide_http_ledger_api(*, ledger_api_url: str) -> LedgerApi:
    """A ledger API client for this base URL."""
    return HttpLedgerApi(ledger_api_url=ledger_api_url)
