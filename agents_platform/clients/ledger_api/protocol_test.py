import unittest

from decoy import Decoy

from agents_platform.clients.ledger_api.protocol import LedgerApi


class LedgerApiProtocolTest(unittest.TestCase):
    def test_decoy_matches_protocol(self) -> None:
        decoy = Decoy()
        client = decoy.mock(cls=LedgerApi)
        decoy.when(client.month_summary(month="2026-10")).then_return(
            {"month": "2026-10", "income_cents": 850000, "spend_cents": 4599}
        )
        body = client.month_summary(month="2026-10")
        self.assertEqual(body["income_cents"], 850000)
        self.assertIsInstance(client, LedgerApi)


if __name__ == "__main__":
    unittest.main()
