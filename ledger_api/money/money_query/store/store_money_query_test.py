import unittest
from datetime import date, datetime, timezone

from decoy import Decoy

from models.account_kind.account_kind import AccountKind
from models.business_purpose.business_purpose import BusinessPurpose
from models.category.category import Category
from models.direction.direction import Direction
from models.ledger_account.ledger_account import LedgerAccount
from models.ledger_transaction.ledger_transaction import LedgerTransaction
from ledger_api.money.money_query.protocol import MoneyQuery
from ledger_api.money.money_query.store.store_money_query import StoreMoneyQuery
from models.month_summary.month_summary import parse_month
from ledger_api.stores.account_store.protocol import AccountStore
from ledger_api.stores.transaction_store.protocol import TransactionStore
from models.transaction_status.transaction_status import TransactionStatus


def _row(
    *,
    transaction_id: str,
    posted_on: date,
    amount_cents: int,
    direction: Direction,
    category: Category | None,
    status: TransactionStatus = TransactionStatus.posted,
    merchant: str = "Shop",
    account_id: str = "acc_checking",
    description: str = "Test",
    business_purpose: BusinessPurpose = BusinessPurpose.unknown,
) -> LedgerTransaction:
    return LedgerTransaction(
        transaction_id=transaction_id,
        user_id="user_seed",
        account_id=account_id,
        posted_on=posted_on,
        amount_cents=amount_cents,
        direction=direction,
        currency="USD",
        merchant=merchant,
        category=category,
        description=description,
        status=status,
        updated_at=datetime(2026, 10, 28, tzinfo=timezone.utc),
        business_purpose=business_purpose,
        refund_of_id=None,
        recurring_series_id=None,
        synced_at=datetime(2026, 10, 29, tzinfo=timezone.utc),
    )


_SEED = [
    _row(
        transaction_id="txn_000001",
        posted_on=date(2026, 10, 28),
        amount_cents=4599,
        direction=Direction.debit,
        category=Category.meals,
        merchant="Blue Bottle Coffee",
        description="Client coffee",
    ),
    _row(
        transaction_id="txn_000002",
        posted_on=date(2026, 10, 25),
        amount_cents=850000,
        direction=Direction.credit,
        category=Category.income,
        merchant="Acme Studio LLC",
        description="Invoice #1042",
    ),
    _row(
        transaction_id="txn_000003",
        posted_on=date(2026, 10, 21),
        amount_cents=2400,
        direction=Direction.debit,
        category=Category.software,
        merchant="Figma",
        account_id="acc_card",
        description="Monthly seat",
    ),
    _row(
        transaction_id="txn_000005",
        posted_on=date(2026, 10, 14),
        amount_cents=2400,
        direction=Direction.credit,
        category=Category.software,
        merchant="Figma",
        account_id="acc_card",
        description="Refund: duplicate seat",
    ),
    _row(
        transaction_id="txn_000004",
        posted_on=date(2026, 10, 14),
        amount_cents=31275,
        direction=Direction.debit,
        category=None,
        status=TransactionStatus.pending,
        merchant="Delta Air Lines",
        account_id="acc_card",
        description="AUS to SFO",
    ),
]


class StoreMoneyQueryTest(unittest.TestCase):
    def setUp(self) -> None:
        self._decoy = Decoy()
        self._transactions = self._decoy.mock(cls=TransactionStore)
        self._accounts = self._decoy.mock(cls=AccountStore)
        self._decoy.when(
            self._transactions.list_all_for_user(user_id="user_seed")
        ).then_return(_SEED)
        self._decoy.when(self._accounts.list_accounts(user_id="user_seed")).then_return(
            [
                LedgerAccount(
                    account_id="acc_card",
                    user_id="user_seed",
                    kind=AccountKind.card,
                ),
                LedgerAccount(
                    account_id="acc_checking",
                    user_id="user_seed",
                    kind=AccountKind.checking,
                ),
            ]
        )
        self._query = StoreMoneyQuery(
            transaction_store=self._transactions,
            account_store=self._accounts,
        )

    def test_query_matches_protocol(self) -> None:
        self.assertIsInstance(self._query, MoneyQuery)

    def test_october_seed_summary(self) -> None:
        summary = self._query.month_summary(user_id="user_seed", month="2026-10")
        self.assertEqual(summary.income_cents, 850000)
        self.assertEqual(summary.spend_cents, 4599)
        by_category = {row.category: row.spend_cents for row in summary.spend_by_category}
        self.assertEqual(by_category["meals"], 4599)
        self.assertEqual(by_category["software"], 0)
        self.assertEqual(summary.pending_count, 1)
        self.assertEqual(summary.uncategorized_count, 1)

    def test_posted_uncategorized_spend_counts_in_totals(self) -> None:
        rows = list(_SEED) + [
            _row(
                transaction_id="txn_000006",
                posted_on=date(2026, 10, 10),
                amount_cents=1200,
                direction=Direction.debit,
                category=None,
            )
        ]
        self._decoy.when(
            self._transactions.list_all_for_user(user_id="user_seed")
        ).then_return(rows)
        summary = self._query.month_summary(user_id="user_seed", month="2026-10")
        by_category = {row.category: row.spend_cents for row in summary.spend_by_category}
        self.assertEqual(by_category["uncategorized"], 1200)
        self.assertEqual(summary.spend_cents, 5799)

    def test_october_seed_safe_to_spend_skips_posted_figma_repeat(self) -> None:
        safe = self._query.safe_to_spend(user_id="user_seed", month="2026-10")
        self.assertEqual(safe.income_cents, 850000)
        self.assertEqual(safe.spend_cents, 4599)
        self.assertEqual(safe.pending_out_cents, 31275)
        self.assertEqual(safe.repeat_cents, 0)
        self.assertEqual(safe.safe_to_spend_cents, 814126)

    def test_repeats_detect_figma_monthly_seat(self) -> None:
        series = self._query.repeats(user_id="user_seed")
        self.assertEqual(len(series), 1)
        self.assertEqual(series[0].merchant, "Figma")
        self.assertEqual(series[0].amount_cents, 2400)

    def test_link_detected_fields_links_figma_refund_even_when_credit_is_earlier(
        self,
    ) -> None:
        figma_debit = next(row for row in _SEED if row.transaction_id == "txn_000003")
        self._decoy.when(
            self._transactions.get_transaction(
                user_id="user_seed",
                transaction_id="txn_000003",
            )
        ).then_return(figma_debit)
        self._decoy.when(
            self._transactions.set_refund_of_id(
                user_id="user_seed",
                transaction_id="txn_000005",
                refund_of_id="txn_000003",
            )
        ).then_return(None)
        self._decoy.when(
            self._transactions.set_recurring_series_id(
                user_id="user_seed",
                transaction_id="txn_000003",
                recurring_series_id="series_acc_card_Figma_2400",
            )
        ).then_return(None)
        self._query.link_detected_fields(user_id="user_seed")
        self._decoy.verify(
            self._transactions.set_refund_of_id(
                user_id="user_seed",
                transaction_id="txn_000005",
                refund_of_id="txn_000003",
            ),
            times=1,
        )

    def test_parse_month_rejects_bad_value(self) -> None:
        with self.assertRaises(ValueError):
            parse_month("2026-13")
        with self.assertRaises(ValueError):
            parse_month("October")


if __name__ == "__main__":
    unittest.main()
