import unittest
from datetime import date, datetime, timezone

from models.business_purpose.business_purpose import BusinessPurpose
from models.category.category import Category
from models.direction.direction import Direction
from models.ledger_transaction.ledger_transaction import (
    parse_ledgerly_transaction,
    parse_posted_on,
    parse_updated_at,
)
from models.transaction_status.transaction_status import TransactionStatus


class LedgerTransactionParseTest(unittest.TestCase):
    def test_parse_posted_on(self) -> None:
        self.assertEqual(parse_posted_on("2026-10-28"), date(2026, 10, 28))

    def test_parse_updated_at_zulu(self) -> None:
        parsed = parse_updated_at("2026-10-28T15:02:11Z")
        self.assertEqual(
            parsed,
            datetime(2026, 10, 28, 15, 2, 11, tzinfo=timezone.utc),
        )

    def test_parse_ledgerly_row_uses_enums_and_dates(self) -> None:
        synced_at = datetime(2026, 10, 29, 12, 0, tzinfo=timezone.utc)
        row = parse_ledgerly_transaction(
            user_id="user_seed",
            row={
                "id": "txn_000001",
                "account_id": "acc_checking",
                "posted_on": "2026-10-28",
                "amount_cents": 4599,
                "direction": "debit",
                "currency": "USD",
                "merchant": "Blue Bottle Coffee",
                "category": "meals",
                "description": "Client coffee",
                "status": "posted",
                "updated_at": "2026-10-28T15:02:11Z",
            },
            synced_at=synced_at,
        )
        self.assertEqual(row.direction, Direction.debit)
        self.assertEqual(row.status, TransactionStatus.posted)
        self.assertEqual(row.category, Category.meals)
        self.assertEqual(row.posted_on, date(2026, 10, 28))
        self.assertEqual(row.business_purpose, BusinessPurpose.unknown)
        api = row.to_api()
        self.assertEqual(api["posted_on"], "2026-10-28")
        self.assertEqual(api["updated_at"], "2026-10-28T15:02:11Z")
        self.assertEqual(api["category"], "meals")

    def test_parse_null_category(self) -> None:
        row = parse_ledgerly_transaction(
            user_id="user_seed",
            row={
                "id": "txn_000004",
                "account_id": "acc_card",
                "posted_on": "2026-10-14",
                "amount_cents": 31275,
                "direction": "debit",
                "currency": "USD",
                "merchant": "Delta Air Lines",
                "category": None,
                "description": "AUS to SFO",
                "status": "pending",
                "updated_at": "2026-10-14T22:18:40Z",
            },
            synced_at=datetime(2026, 10, 29, tzinfo=timezone.utc),
        )
        self.assertIsNone(row.category)
        self.assertEqual(row.status, TransactionStatus.pending)

    def test_unknown_category_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_ledgerly_transaction(
                user_id="user_seed",
                row={
                    "id": "txn_x",
                    "account_id": "acc_checking",
                    "posted_on": "2026-10-01",
                    "amount_cents": 100,
                    "direction": "debit",
                    "currency": "USD",
                    "merchant": "Shop",
                    "category": "office",
                    "description": "Paper",
                    "status": "posted",
                    "updated_at": "2026-10-01T00:00:00Z",
                },
                synced_at=datetime(2026, 10, 29, tzinfo=timezone.utc),
            )


if __name__ == "__main__":
    unittest.main()
