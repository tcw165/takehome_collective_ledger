import unittest

from ledger_api.clients.ledgerly.protocol import LedgerlyClient


class _FullClient:
    def health(self) -> dict[str, object]:
        return {"status": "ok"}

    def list_transactions(
        self,
        *,
        limit: int,
        cursor: str | None,
    ) -> dict[str, object]:
        del limit, cursor
        return {"data": [], "next_cursor": None}

    def get_transaction(
        self,
        *,
        transaction_id: str,
    ) -> dict[str, object]:
        del transaction_id
        return {}

    def update_transaction(
        self,
        *,
        transaction_id: str,
        category: str | None,
        description: str | None,
        clear_category: bool,
    ) -> dict[str, object]:
        del transaction_id, category, description, clear_category
        return {}


class _HealthOnly:
    def health(self) -> dict[str, object]:
        return {"status": "ok"}


class LedgerlyProtocolTest(unittest.TestCase):
    def test_full_client_matches_protocol(self) -> None:
        self.assertIsInstance(_FullClient(), LedgerlyClient)

    def test_partial_client_does_not_match_protocol(self) -> None:
        self.assertNotIsInstance(_HealthOnly(), LedgerlyClient)


if __name__ == "__main__":
    unittest.main()
