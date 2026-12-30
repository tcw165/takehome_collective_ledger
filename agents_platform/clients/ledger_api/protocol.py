"""Ledger HTTP client protocol. Implementations live in child modules."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class LedgerApi(Protocol):
    """Reads and writes ledger facts through the ledger HTTP API."""

    def list_transactions(
        self,
        *,
        limit: int,
        cursor: str | None,
        category: str | None,
        posted_from: str | None,
        posted_to: str | None,
        account_id: str | None,
        status: str | None,
    ) -> dict[str, object]:
        """One page of transactions. Callers pass ``limit`` and ``cursor``."""
        ...

    def month_summary(self, *, month: str) -> dict[str, object]:
        """Trusted month totals for ``YYYY-MM``."""
        ...

    def safe_to_spend(self, *, month: str) -> dict[str, object]:
        """Flow-based safe-to-spend for ``YYYY-MM``."""
        ...

    def recategorize(
        self,
        *,
        transaction_id: str,
        category: str,
    ) -> dict[str, object]:
        """Write category through the ledger API so Ledgerly stays in sync."""
        ...

    def set_business_purpose(
        self,
        *,
        transaction_id: str,
        business_purpose: str,
    ) -> dict[str, object]:
        """Set the app-owned business purpose on one transaction."""
        ...

    def sync(self) -> dict[str, object]:
        """Ask the ledger API to page Ledgerly into the ledger database."""
        ...
