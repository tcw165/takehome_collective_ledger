import os
import unittest
from typing import override

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
from dependency_injector import providers
from django.test import Client

django.setup()

from di.container import prepare_app
from di.deps import (
    bind_app_container,
    get_app_container,
    reset_app_container_for_tests,
)
from clients.ledger_db.protocol import LedgerDb
from clients.ledgerly.protocol import LedgerlyClient


class _FakeLedgerly(LedgerlyClient):
    def __init__(self) -> None:
        self.list_calls: list[tuple[int, str | None]] = []

    @override
    def health(self) -> dict[str, object]:
        return {"status": "ok"}

    @override
    def list_transactions(
        self,
        *,
        limit: int,
        cursor: str | None,
    ) -> dict[str, object]:
        self.list_calls.append((limit, cursor))
        return {
            "data": [
                {
                    "id": "txn_000001",
                    "merchant": "Blue Bottle Coffee",
                }
            ],
            "next_cursor": None,
        }

    @override
    def get_transaction(
        self,
        *,
        transaction_id: str,
    ) -> dict[str, object]:
        del transaction_id
        return {}

    @override
    def update_transaction(
        self,
        *,
        transaction_id: str,
        category: str | None,
        description: str | None,
    ) -> dict[str, object]:
        del transaction_id, category, description
        return {}


class _FakeDb(LedgerDb):
    def __init__(self) -> None:
        self.ping_count = 0

    @override
    def ping(self) -> None:
        self.ping_count += 1


class ViewsTest(unittest.TestCase):
    def setUp(self) -> None:
        reset_app_container_for_tests()
        bind_app_container(container=prepare_app())
        self._ledgerly = _FakeLedgerly()
        self._db = _FakeDb()
        container = get_app_container()
        container.ledgerly_client.override(providers.Object(self._ledgerly))
        container.ledger_db.override(providers.Object(self._db))
        self._client = Client()

    def tearDown(self) -> None:
        container = get_app_container()
        container.ledgerly_client.reset_override()
        container.ledger_db.reset_override()
        reset_app_container_for_tests()

    def test_ping_uses_container_db_and_vendor(self) -> None:
        response = self._client.get("/api/ping")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"db": "ok", "vendor": "ok"})
        self.assertEqual(self._db.ping_count, 1)

    def test_transactions_uses_container_client(self) -> None:
        response = self._client.get("/api/transactions")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "results": [
                    {
                        "id": "txn_000001",
                        "merchant": "Blue Bottle Coffee",
                    }
                ]
            },
        )
        self.assertEqual(self._ledgerly.list_calls, [(50, None)])


if __name__ == "__main__":
    unittest.main()
