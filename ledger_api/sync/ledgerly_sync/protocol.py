"""Ledgerly sync protocol.

Pages the vendor feed into the ledger database. Implementations live in child
modules and depend on this protocol.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class LedgerlySync(Protocol):
    """Copies Ledgerly pages into the ledger store."""

    def sync_user(self, *, user_id: str) -> int:
        """Page through Ledgerly and upsert each row. Return the row count."""
        ...
