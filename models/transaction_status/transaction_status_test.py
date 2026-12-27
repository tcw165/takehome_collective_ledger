import unittest

from models.transaction_status.transaction_status import (
    TransactionStatus,
    parse_transaction_status,
)


class TransactionStatusTest(unittest.TestCase):
    def test_parse_known_values(self) -> None:
        self.assertEqual(parse_transaction_status("pending"), TransactionStatus.pending)
        self.assertEqual(parse_transaction_status("posted"), TransactionStatus.posted)

    def test_parse_unknown_value_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_transaction_status("settled")


if __name__ == "__main__":
    unittest.main()
