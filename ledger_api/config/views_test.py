import os
import unittest
from datetime import date, datetime, timezone

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ledger_api.config.settings")

import django
from decoy import Decoy
from dependency_injector import providers
from django.test import Client

django.setup()

from models.business_purpose.business_purpose import BusinessPurpose
from models.category.category import Category
from ledger_api.clients.ledger_db.protocol import LedgerDb
from ledger_api.clients.ledgerly.protocol import LedgerlyClient
from ledger_api.di.container import prepare_app
from ledger_api.di.deps import (
    bind_app_container,
    get_app_container,
    reset_app_container_for_tests,
)
from models.direction.direction import Direction
from models.ledger_transaction.ledger_transaction import LedgerTransaction
from models.ledger_user.ledger_user import LedgerUser
from ledger_api.money.money_query.protocol import MoneyQuery
from models.month_summary.month_summary import CategorySpend, MonthSummary
from ledger_api.stores.transaction_store.protocol import TransactionStore
from ledger_api.stores.user_store.protocol import UserStore
from ledger_api.sync.ledgerly_sync.protocol import LedgerlySync
from models.transaction_page.transaction_page import TransactionPage
from models.transaction_status.transaction_status import TransactionStatus


def _user() -> LedgerUser:
    return LedgerUser(
        user_id="user_seed",
        display_name="Seed user",
        created_at=datetime(2026, 10, 1, tzinfo=timezone.utc),
    )


def _txn() -> LedgerTransaction:
    return LedgerTransaction(
        transaction_id="txn_000001",
        user_id="user_seed",
        account_id="acc_checking",
        posted_on=date(2026, 10, 28),
        amount_cents=4599,
        direction=Direction.debit,
        currency="USD",
        merchant="Blue Bottle Coffee",
        category=Category.meals,
        description="Client coffee",
        status=TransactionStatus.posted,
        updated_at=datetime(2026, 10, 28, 15, 2, 11, tzinfo=timezone.utc),
        business_purpose=BusinessPurpose.unknown,
        refund_of_id=None,
        recurring_series_id=None,
        synced_at=datetime(2026, 10, 29, tzinfo=timezone.utc),
    )


class ViewsTest(unittest.TestCase):
    def setUp(self) -> None:
        reset_app_container_for_tests()
        bind_app_container(container=prepare_app())
        self._decoy = Decoy()
        self._ledgerly = self._decoy.mock(cls=LedgerlyClient)
        self._db = self._decoy.mock(cls=LedgerDb)
        self._user_store = self._decoy.mock(cls=UserStore)
        self._ledgerly_sync = self._decoy.mock(cls=LedgerlySync)
        self._transaction_store = self._decoy.mock(cls=TransactionStore)
        self._money_query = self._decoy.mock(cls=MoneyQuery)
        self._decoy.when(self._ledgerly.health()).then_return({"status": "ok"})
        self._decoy.when(self._user_store.get_seeded_user()).then_return(_user())
        container = get_app_container()
        container.ledgerly_client.override(providers.Object(self._ledgerly))
        container.ledger_db.override(providers.Object(self._db))
        container.user_store.override(providers.Object(self._user_store))
        container.ledgerly_sync.override(providers.Object(self._ledgerly_sync))
        container.transaction_store.override(providers.Object(self._transaction_store))
        container.money_query.override(providers.Object(self._money_query))
        self._client = Client()

    def tearDown(self) -> None:
        container = get_app_container()
        container.ledgerly_client.reset_override()
        container.ledger_db.reset_override()
        container.user_store.reset_override()
        container.ledgerly_sync.reset_override()
        container.transaction_store.reset_override()
        container.money_query.reset_override()
        reset_app_container_for_tests()
        self._decoy.reset()

    def test_ping_uses_container_db_and_vendor(self) -> None:
        response = self._client.get("/api/ping")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"db": "ok", "vendor": "ok"})
        self._decoy.verify(self._db.ping(), times=1)

    def test_transactions_reads_store_page(self) -> None:
        self._decoy.when(
            self._transaction_store.list_transactions(
                user_id="user_seed",
                limit=50,
                cursor=None,
                category=None,
                posted_from=None,
                posted_to=None,
                account_id=None,
                status=None,
            )
        ).then_return(
            TransactionPage(transactions=[_txn()], next_cursor="next")
        )
        response = self._client.get("/api/transactions")
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["user_id"], "user_seed")
        self.assertEqual(body["transactions"][0]["id"], "txn_000001")
        self.assertEqual(body["next_cursor"], "next")

    def test_transactions_page_two_uses_cursor(self) -> None:
        self._decoy.when(
            self._transaction_store.list_transactions(
                user_id="user_seed",
                limit=50,
                cursor="abc",
                category=None,
                posted_from=None,
                posted_to=None,
                account_id=None,
                status=None,
            )
        ).then_return(TransactionPage(transactions=[], next_cursor=None))
        response = self._client.get("/api/transactions?cursor=abc")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["next_cursor"])

    def test_limit_above_100_returns_400(self) -> None:
        response = self._client.get("/api/transactions?limit=101")
        self.assertEqual(response.status_code, 400)

    def test_summary_invalid_month_returns_400(self) -> None:
        response = self._client.get("/api/summary?month=October")
        self.assertEqual(response.status_code, 400)

    def test_summary_uses_money_query(self) -> None:
        self._decoy.when(
            self._money_query.month_summary(user_id="user_seed", month="2026-10")
        ).then_return(
            MonthSummary(
                user_id="user_seed",
                month="2026-10",
                income_cents=850000,
                spend_cents=4599,
                spend_by_category=[
                    CategorySpend(
                        category="meals",
                        spend_cents=4599,
                        deductible_hint_cents=None,
                    )
                ],
                pending_count=1,
                uncategorized_count=1,
                unknown_purpose_count=5,
            )
        )
        response = self._client.get("/api/summary?month=2026-10")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["income_cents"], 850000)
        self.assertEqual(response.json()["spend_cents"], 4599)
        self._decoy.verify(
            self._money_query.link_detected_fields(user_id="user_seed"),
            times=1,
        )

    def test_recategorize_updates_vendor_then_store(self) -> None:
        vendor_row = {
            "id": "txn_000001",
            "account_id": "acc_checking",
            "posted_on": "2026-10-28",
            "amount_cents": 4599,
            "direction": "debit",
            "currency": "USD",
            "merchant": "Blue Bottle Coffee",
            "category": "travel",
            "description": "Client coffee",
            "status": "posted",
            "updated_at": "2026-10-28T15:02:11Z",
        }
        self._decoy.when(
            self._ledgerly.update_transaction(
                transaction_id="txn_000001",
                category="travel",
                description=None,
            )
        ).then_return(vendor_row)
        stored = _txn()
        recategorized = LedgerTransaction(
            transaction_id=stored.transaction_id,
            user_id=stored.user_id,
            account_id=stored.account_id,
            posted_on=stored.posted_on,
            amount_cents=stored.amount_cents,
            direction=stored.direction,
            currency=stored.currency,
            merchant=stored.merchant,
            category=Category.travel,
            description=stored.description,
            status=stored.status,
            updated_at=stored.updated_at,
            business_purpose=stored.business_purpose,
            refund_of_id=stored.refund_of_id,
            recurring_series_id=stored.recurring_series_id,
            synced_at=stored.synced_at,
        )
        self._decoy.when(
            self._transaction_store.get_transaction(
                user_id="user_seed",
                transaction_id="txn_000001",
            )
        ).then_return(recategorized)
        response = self._client.patch(
            "/api/transactions/txn_000001",
            data={"category": "travel"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["category"], "travel")
        self._decoy.verify(
            self._ledgerly.update_transaction(
                transaction_id="txn_000001",
                category="travel",
                description=None,
            ),
            times=1,
        )

    def test_sync_uses_container_sync(self) -> None:
        self._decoy.when(
            self._ledgerly_sync.sync_user(user_id="user_seed")
        ).then_return(5)
        response = self._client.post("/api/sync")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {"user_id": "user_seed", "synced_count": 5},
        )
        self._decoy.verify(self._ledgerly_sync.sync_user(user_id="user_seed"), times=1)


if __name__ == "__main__":
    unittest.main()
