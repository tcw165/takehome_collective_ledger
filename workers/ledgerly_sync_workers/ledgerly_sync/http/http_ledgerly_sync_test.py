import os
import unittest
from datetime import datetime, timezone

os.environ["DJANGO_SETTINGS_MODULE"] = "workers.ledgerly_sync_workers.settings.django_settings"
os.environ["LEDGERLY_SYNC_SQLITE"] = "1"

import django
from decoy import Decoy
from django.core.management import call_command

django.setup()

from models.business_purpose.business_purpose import BusinessPurpose
from models.category.category import Category
from ledger_api.clients.ledger_db.protocol import LedgerDb
from ledger_api.clients.ledgerly.protocol import LedgerlyClient
from models.direction.direction import Direction
from ledger_api.ledger.models import LedgerTransactionRow
from ledger_api.stores.transaction_store.django.django_transaction_store import (
    DjangoTransactionStore,
)
from workers.ledgerly_sync_workers.ledgerly_sync.http.http_ledgerly_sync import (
    HttpLedgerlySync,
    provide_http_ledgerly_sync,
)
from workers.ledgerly_sync_workers.ledgerly_sync.protocol import LedgerlySync
from models.transaction_status.transaction_status import TransactionStatus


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
    @classmethod
    def setUpClass(cls) -> None:
        call_command("migrate", verbosity=0, interactive=False)

    def setUp(self) -> None:
        LedgerTransactionRow.objects.all().delete()
        self._decoy = Decoy()
        self._ledgerly = self._decoy.mock(cls=LedgerlyClient)
        ledger_db = self._decoy.mock(cls=LedgerDb)
        self._store = DjangoTransactionStore(ledger_db=ledger_db)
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

        count = self._sync.sync_user(user_id="user_seed")

        self.assertEqual(count, 2)
        stored_first = self._store.get_transaction(
            user_id="user_seed",
            transaction_id="txn_000003",
        )
        stored_second = self._store.get_transaction(
            user_id="user_seed",
            transaction_id="txn_000004",
        )
        self.assertIsNotNone(stored_first)
        self.assertIsNotNone(stored_second)
        assert stored_first is not None
        assert stored_second is not None
        self.assertEqual(stored_first.direction, Direction.debit)
        self.assertEqual(stored_first.status, TransactionStatus.posted)
        self.assertEqual(stored_first.category, Category.software)
        self.assertEqual(stored_second.status, TransactionStatus.pending)
        self.assertIsNone(stored_second.category)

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
        self._decoy.when(
            self._ledgerly.list_transactions(limit=100, cursor=None)
        ).then_return({"data": [pending], "next_cursor": None})
        self._sync.sync_user(user_id="user_seed")
        self._decoy.when(
            self._ledgerly.list_transactions(limit=100, cursor=None)
        ).then_return({"data": [posted], "next_cursor": None})
        self._sync.sync_user(user_id="user_seed")

        stored = self._store.get_transaction(
            user_id="user_seed",
            transaction_id="txn_000004",
        )
        self.assertIsNotNone(stored)
        assert stored is not None
        self.assertEqual(stored.status, TransactionStatus.posted)
        self.assertEqual(stored.category, Category.travel)
        self.assertEqual(LedgerTransactionRow.objects.count(), 1)

    def test_business_purpose_survives_vendor_recategorize(self) -> None:
        original = _vendor_row(
            transaction_id="txn_000003",
            posted_on="2026-10-21",
            category="software",
            status="posted",
        )
        recategorized = _vendor_row(
            transaction_id="txn_000003",
            posted_on="2026-10-21",
            category="travel",
            status="posted",
        )
        self._decoy.when(
            self._ledgerly.list_transactions(limit=100, cursor=None)
        ).then_return({"data": [original], "next_cursor": None})
        self._sync.sync_user(user_id="user_seed")
        self._store.set_business_purpose(
            user_id="user_seed",
            transaction_id="txn_000003",
            business_purpose=BusinessPurpose.business,
        )
        self._decoy.when(
            self._ledgerly.list_transactions(limit=100, cursor=None)
        ).then_return({"data": [recategorized], "next_cursor": None})
        self._sync.sync_user(user_id="user_seed")

        stored = self._store.get_transaction(
            user_id="user_seed",
            transaction_id="txn_000003",
        )
        self.assertIsNotNone(stored)
        assert stored is not None
        self.assertEqual(stored.category, Category.travel)
        self.assertEqual(stored.business_purpose, BusinessPurpose.business)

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
