import os
import unittest
from datetime import date, datetime, timedelta, timezone

os.environ["DJANGO_SETTINGS_MODULE"] = "ledger_api.config.settings_sqlite"

import django
from decoy import Decoy
from django.core.management import call_command

django.setup()

from models.business_purpose.business_purpose import BusinessPurpose
from models.category.category import Category
from ledger_api.clients.ledger_db.protocol import LedgerDb
from models.direction.direction import Direction
from ledger_api.ledger.models import LedgerTransactionRow
from models.ledger_transaction.ledger_transaction import LedgerTransaction
from ledger_api.stores.transaction_store.django.django_transaction_store import (
    DjangoTransactionStore,
    provide_django_transaction_store,
)
from ledger_api.stores.transaction_store.protocol import TransactionStore
from models.transaction_status.transaction_status import TransactionStatus


def _row(
    *,
    transaction_id: str,
    posted_on: date,
    category: Category | None = Category.meals,
    account_id: str = "acc_checking",
    status: TransactionStatus = TransactionStatus.posted,
    business_purpose: BusinessPurpose = BusinessPurpose.unknown,
) -> LedgerTransaction:
    return LedgerTransaction(
        transaction_id=transaction_id,
        user_id="user_seed",
        account_id=account_id,
        posted_on=posted_on,
        amount_cents=1000,
        direction=Direction.debit,
        currency="USD",
        merchant="Shop",
        category=category,
        description="Test",
        status=status,
        updated_at=datetime(2026, 10, 28, 12, 0, tzinfo=timezone.utc),
        business_purpose=business_purpose,
        refund_of_id=None,
        recurring_series_id=None,
        synced_at=datetime(2026, 10, 29, 12, 0, tzinfo=timezone.utc),
    )


class DjangoTransactionStoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        call_command("migrate", verbosity=0, interactive=False)

    def setUp(self) -> None:
        LedgerTransactionRow.objects.all().delete()
        self._decoy = Decoy()
        self._ledger_db = self._decoy.mock(cls=LedgerDb)
        self._store = DjangoTransactionStore(ledger_db=self._ledger_db)

    def test_store_matches_protocol(self) -> None:
        self.assertIsInstance(self._store, TransactionStore)
        self.assertIsInstance(
            provide_django_transaction_store(ledger_db=self._ledger_db),
            TransactionStore,
        )

    def test_pages_more_rows_than_limit(self) -> None:
        start = date(2026, 10, 1)
        for index in range(5):
            self._store.upsert_from_ledgerly(
                user_id="user_seed",
                row=_row(
                    transaction_id=f"txn_{index:06d}",
                    posted_on=start + timedelta(days=index),
                ),
            )
        first = self._store.list_transactions(
            user_id="user_seed",
            limit=2,
            cursor=None,
            categories=[],
            include_uncategorized=False,
            posted_from=None,
            posted_to=None,
            account_id=None,
            status=None,
        )
        self.assertEqual(
            [row.transaction_id for row in first.transactions],
            ["txn_000004", "txn_000003"],
        )
        self.assertIsNotNone(first.next_cursor)
        second = self._store.list_transactions(
            user_id="user_seed",
            limit=2,
            cursor=first.next_cursor,
            categories=[],
            include_uncategorized=False,
            posted_from=None,
            posted_to=None,
            account_id=None,
            status=None,
        )
        self.assertEqual(
            [row.transaction_id for row in second.transactions],
            ["txn_000002", "txn_000001"],
        )
        third = self._store.list_transactions(
            user_id="user_seed",
            limit=2,
            cursor=second.next_cursor,
            categories=[],
            include_uncategorized=False,
            posted_from=None,
            posted_to=None,
            account_id=None,
            status=None,
        )
        self.assertEqual(
            [row.transaction_id for row in third.transactions],
            ["txn_000000"],
        )
        self.assertIsNone(third.next_cursor)

    def test_filter_plus_cursor_stays_on_filtered_set(self) -> None:
        start = date(2026, 10, 1)
        for index in range(4):
            self._store.upsert_from_ledgerly(
                user_id="user_seed",
                row=_row(
                    transaction_id=f"txn_meals_{index}",
                    posted_on=start + timedelta(days=index),
                    category=Category.meals,
                ),
            )
            self._store.upsert_from_ledgerly(
                user_id="user_seed",
                row=_row(
                    transaction_id=f"txn_soft_{index}",
                    posted_on=start + timedelta(days=index),
                    category=Category.software,
                ),
            )
        first = self._store.list_transactions(
            user_id="user_seed",
            limit=2,
            cursor=None,
            categories=[Category.meals],
            include_uncategorized=False,
            posted_from=None,
            posted_to=None,
            account_id=None,
            status=None,
        )
        self.assertTrue(all(row.category == Category.meals for row in first.transactions))
        second = self._store.list_transactions(
            user_id="user_seed",
            limit=2,
            cursor=first.next_cursor,
            categories=[Category.meals],
            include_uncategorized=False,
            posted_from=None,
            posted_to=None,
            account_id=None,
            status=None,
        )
        self.assertEqual(len(second.transactions), 2)
        self.assertTrue(all(row.category == Category.meals for row in second.transactions))
        self.assertIsNone(second.next_cursor)

    def test_upsert_keeps_app_owned_purpose(self) -> None:
        original = _row(
            transaction_id="txn_000001",
            posted_on=date(2026, 10, 28),
            business_purpose=BusinessPurpose.business,
        )
        self._store.upsert_from_ledgerly(user_id="user_seed", row=original)
        recategorized = _row(
            transaction_id="txn_000001",
            posted_on=date(2026, 10, 28),
            category=Category.travel,
            business_purpose=BusinessPurpose.unknown,
        )
        self._store.upsert_from_ledgerly(user_id="user_seed", row=recategorized)
        stored = self._store.get_transaction(
            user_id="user_seed",
            transaction_id="txn_000001",
        )
        self.assertIsNotNone(stored)
        assert stored is not None
        self.assertEqual(stored.category, Category.travel)
        self.assertEqual(stored.business_purpose, BusinessPurpose.business)

    def test_date_range_is_inclusive(self) -> None:
        self._store.upsert_from_ledgerly(
            user_id="user_seed",
            row=_row(transaction_id="txn_early", posted_on=date(2026, 10, 10)),
        )
        self._store.upsert_from_ledgerly(
            user_id="user_seed",
            row=_row(transaction_id="txn_mid", posted_on=date(2026, 10, 14)),
        )
        self._store.upsert_from_ledgerly(
            user_id="user_seed",
            row=_row(transaction_id="txn_late", posted_on=date(2026, 10, 28)),
        )
        page = self._store.list_transactions(
            user_id="user_seed",
            limit=50,
            cursor=None,
            categories=[],
            include_uncategorized=False,
            posted_from=date(2026, 10, 14),
            posted_to=date(2026, 10, 28),
            account_id=None,
            status=None,
        )
        self.assertEqual(
            [row.transaction_id for row in page.transactions],
            ["txn_late", "txn_mid"],
        )

    def test_multi_category_and_uncategorized_filter(self) -> None:
        self._store.upsert_from_ledgerly(
            user_id="user_seed",
            row=_row(
                transaction_id="txn_meals",
                posted_on=date(2026, 10, 20),
                category=Category.meals,
            ),
        )
        self._store.upsert_from_ledgerly(
            user_id="user_seed",
            row=_row(
                transaction_id="txn_travel",
                posted_on=date(2026, 10, 19),
                category=Category.travel,
            ),
        )
        self._store.upsert_from_ledgerly(
            user_id="user_seed",
            row=_row(
                transaction_id="txn_none",
                posted_on=date(2026, 10, 18),
                category=None,
            ),
        )
        self._store.upsert_from_ledgerly(
            user_id="user_seed",
            row=_row(
                transaction_id="txn_soft",
                posted_on=date(2026, 10, 17),
                category=Category.software,
            ),
        )
        page = self._store.list_transactions(
            user_id="user_seed",
            limit=50,
            cursor=None,
            categories=[Category.meals, Category.travel],
            include_uncategorized=True,
            posted_from=None,
            posted_to=None,
            account_id=None,
            status=None,
        )
        self.assertEqual(
            [row.transaction_id for row in page.transactions],
            ["txn_meals", "txn_travel", "txn_none"],
        )
        options = self._store.list_categories(user_id="user_seed")
        self.assertEqual(options.categories, ["meals", "software", "travel"])
        self.assertTrue(options.has_uncategorized)


if __name__ == "__main__":
    unittest.main()
