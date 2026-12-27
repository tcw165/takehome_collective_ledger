import unittest
from datetime import date

from models.transaction_cursor.transaction_cursor import (
    decode_transaction_cursor,
    encode_transaction_cursor,
)


class TransactionCursorTest(unittest.TestCase):
    def test_round_trip(self) -> None:
        cursor = encode_transaction_cursor(
            posted_on=date(2026, 10, 28),
            transaction_id="txn_000001",
        )
        self.assertEqual(
            decode_transaction_cursor(cursor),
            (date(2026, 10, 28), "txn_000001"),
        )

    def test_malformed_cursor_raises(self) -> None:
        with self.assertRaises(ValueError):
            decode_transaction_cursor("not-a-cursor")


if __name__ == "__main__":
    unittest.main()
