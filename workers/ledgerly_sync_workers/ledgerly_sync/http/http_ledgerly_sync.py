"""HTTP Ledgerly client implementation of ledger sync."""

from collections.abc import Callable
from datetime import datetime, timezone
from typing import override

from ledger_api.clients.ledgerly.protocol import LedgerlyClient
from models.ledger_transaction.ledger_transaction import parse_ledgerly_transaction
from ledger_api.stores.transaction_store.protocol import TransactionStore
from workers.ledgerly_sync_workers.ledgerly_sync.protocol import LedgerlySync
from models.transaction_page.transaction_page import MAX_PAGE_LIMIT


class HttpLedgerlySync(LedgerlySync):
    """Pages Ledgerly over the client protocol and upserts each parsed row."""

    def __init__(
        self,
        *,
        ledgerly_client: LedgerlyClient,
        transaction_store: TransactionStore,
        now: Callable[[], datetime] | None = None,
    ) -> None:
        self._ledgerly_client = ledgerly_client
        self._transaction_store = transaction_store
        self._now = now if now is not None else _utc_now

    @override
    def sync_user(self, *, user_id: str) -> int:
        synced_count = 0
        cursor: str | None = None
        while True:
            page = self._ledgerly_client.list_transactions(
                limit=MAX_PAGE_LIMIT,
                cursor=cursor,
            )
            data = page["data"]
            if not isinstance(data, list):
                raise TypeError("Ledgerly page data is not a list")
            synced_at = self._now()
            for raw_row in data:
                if not isinstance(raw_row, dict):
                    raise TypeError("Ledgerly row is not an object")
                row = parse_ledgerly_transaction(
                    user_id=user_id,
                    row=raw_row,
                    synced_at=synced_at,
                )
                self._transaction_store.upsert_from_ledgerly(
                    user_id=user_id,
                    row=row,
                )
                synced_count += 1
            next_cursor = page["next_cursor"]
            if next_cursor is None:
                break
            if not isinstance(next_cursor, str):
                raise TypeError("Ledgerly next_cursor must be a string or null")
            cursor = next_cursor
        return synced_count


def provide_http_ledgerly_sync(
    *,
    ledgerly_client: LedgerlyClient,
    transaction_store: TransactionStore,
) -> LedgerlySync:
    """A Ledgerly sync that writes through the transaction store."""
    return HttpLedgerlySync(
        ledgerly_client=ledgerly_client,
        transaction_store=transaction_store,
    )


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)
