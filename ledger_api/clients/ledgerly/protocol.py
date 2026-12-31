"""Ledgerly client protocol.

Ledgerly is a third-party transaction feed. This module is the parent
interface. Implementations live in child modules and depend on this protocol.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class LedgerlyClient(Protocol):
    """Reads and updates transactions on Ledgerly."""

    def health(self) -> dict[str, object]:
        """Return the vendor health body.

        Returns a mapping that includes ``status``.
        """
        ...

    def list_transactions(
        self,
        *,
        limit: int,
        cursor: str | None,
    ) -> dict[str, object]:
        """Return one page of transactions.

        ``cursor`` is the vendor ``next_cursor`` from the previous page, or
        ``None`` for the first page. Returns ``data`` and ``next_cursor``.
        """
        ...

    def get_transaction(
        self,
        *,
        transaction_id: str,
    ) -> dict[str, object]:
        """Return one transaction by id."""
        ...

    def update_transaction(
        self,
        *,
        transaction_id: str,
        category: str | None,
        description: str | None,
        clear_category: bool,
    ) -> dict[str, object]:
        """Change category and/or description.

        ``None`` leaves that field unchanged unless ``clear_category`` is
        True, in which case Ledgerly stores a null category. Returns the
        updated transaction.
        """
        ...
