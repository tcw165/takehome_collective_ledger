import unittest
from datetime import datetime, timezone

from decoy import Decoy

from ledger_api.clients.ledgerly.protocol import LedgerlyClient
from ledger_api.stores.transaction_store.protocol import TransactionStore
from models.ledger_transaction.ledger_transaction import parse_ledgerly_transaction
from workers.ledgerly_sync_workers.ledgerly_sync.http.http_ledgerly_sync import (
    HttpLedgerlySync,
    provide_http_ledgerly_sync,
)
from workers.ledgerly_sync_workers.ledgerly_sync.protocol import LedgerlySync


def _vendor_row(
    *,
    transaction_id: str,
    posted_on: str,
    category: str | None,
    status: str,
    description: str = "Test",
) -> dict[str, object]:
    return {
        "id": transaction_id,
        "account_id": "acc_card",
        "posted_on": posted_on,
        "amount_cents": 2400,
        "direction": "debit",
        "currency": "USD",
        "merchant": "Figma",
        "category": category,
        "description": description,
        "status": status,
        "updated_at": f"{posted_on}T00:00:05Z",
    }


class HttpLedgerlySyncTest(unittest.TestCase):
    def setUp(self) -> None:
        self._decoy = Decoy()
        self._ledgerly = self._decoy.mock(cls=LedgerlyClient)
        self._store = self._decoy.mock(cls=TransactionStore)
        self._synced_at = datetime(2026, 10, 29, 12, 0, tzinfo=timezone.utc)
        self._sync = HttpLedgerlySync(
            ledgerly_client=self._ledgerly,
            transaction_store=self._store,
            now=lambda: self._synced_at,
        )

    def tearDown(self) -> None:
        self._decoy.reset()

    def test_sync_matches_protocol(self) -> None:
        self.assertIsInstance(self._sync, LedgerlySync)
        self.assertIsInstance(
            provide_http_ledgerly_sync(
                ledgerly_client=self._ledgerly,
                transaction_store=self._store,
            ),
            LedgerlySync,
        )

    def test_pages_two_vendor_pages(self) -> None:
        first = _vendor_row(
            transaction_id="txn_000003",
            posted_on="2026-10-21",
            category="software",
            status="posted",
        )
        second = _vendor_row(
            transaction_id="txn_000004",
            posted_on="2026-10-14",
            category=None,
            status="pending",
        )
        self._decoy.when(
            self._ledgerly.list_transactions(limit=100, cursor=None)
        ).then_return({"data": [first], "next_cursor": "page-2"})
        self._decoy.when(
            self._ledgerly.list_transactions(limit=100, cursor="page-2")
        ).then_return({"data": [second], "next_cursor": None})
        first_row = parse_ledgerly_transaction(
            user_id="user_seed",
            row=first,
            synced_at=self._synced_at,
        )
        second_row = parse_ledgerly_transaction(
            user_id="user_seed",
            row=second,
            synced_at=self._synced_at,
        )
        self._decoy.when(
            self._store.upsert_from_ledgerly(user_id="user_seed", row=first_row)
        ).then_return(None)
        self._decoy.when(
            self._store.upsert_from_ledgerly(user_id="user_seed", row=second_row)
        ).then_return(None)

        count = self._sync.sync_user(user_id="user_seed")

        self.assertEqual(count, 2)
        self._decoy.verify(
            self._store.upsert_from_ledgerly(user_id="user_seed", row=first_row),
            times=1,
        )
        self._decoy.verify(
            self._store.upsert_from_ledgerly(user_id="user_seed", row=second_row),
            times=1,
        )

    def test_pending_row_updates_in_place(self) -> None:
        pending = _vendor_row(
            transaction_id="txn_000004",
            posted_on="2026-10-14",
            category=None,
            status="pending",
            description="AUS to SFO",
        )
        posted = _vendor_row(
            transaction_id="txn_000004",
            posted_on="2026-10-14",
            category="travel",
            status="posted",
            description="AUS to SFO",
        )
        pending_row = parse_ledgerly_transaction(
            user_id="user_seed",
            row=pending,
            synced_at=self._synced_at,
        )
        posted_row = parse_ledgerly_transaction(
            user_id="user_seed",
            row=posted,
            synced_at=self._synced_at,
        )
        self._decoy.when(
            self._ledgerly.list_transactions(limit=100, cursor=None)
        ).then_return({"data": [pending], "next_cursor": None})
        self._decoy.when(
            self._store.upsert_from_ledgerly(user_id="user_seed", row=pending_row)
        ).then_return(None)
        self._sync.sync_user(user_id="user_seed")
        self._decoy.when(
            self._ledgerly.list_transactions(limit=100, cursor=None)
        ).then_return({"data": [posted], "next_cursor": None})
        self._decoy.when(
            self._store.upsert_from_ledgerly(user_id="user_seed", row=posted_row)
        ).then_return(None)
        self._sync.sync_user(user_id="user_seed")
        self._decoy.verify(
            self._store.upsert_from_ledgerly(user_id="user_seed", row=pending_row),
            times=1,
        )
        self._decoy.verify(
            self._store.upsert_from_ledgerly(user_id="user_seed", row=posted_row),
            times=1,
        )

    def test_unknown_category_fails_sync(self) -> None:
        unknown = _vendor_row(
            transaction_id="txn_x",
            posted_on="2026-10-01",
            category="office",
            status="posted",
        )
        self._decoy.when(
            self._ledgerly.list_transactions(limit=100, cursor=None)
        ).then_return({"data": [unknown], "next_cursor": None})
        with self.assertRaises(ValueError):
            self._sync.sync_user(user_id="user_seed")


if __name__ == "__main__":
    unittest.main()
