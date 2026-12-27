import unittest

from ledger_api.clients.ledger_db.protocol import LedgerDb


class _PingDb:
    def ping(self) -> None:
        return None


class _Empty:
    pass


class LedgerDbProtocolTest(unittest.TestCase):
    def test_ping_db_matches_protocol(self) -> None:
        self.assertIsInstance(_PingDb(), LedgerDb)

    def test_empty_object_does_not_match_protocol(self) -> None:
        self.assertNotIsInstance(_Empty(), LedgerDb)


if __name__ == "__main__":
    unittest.main()
