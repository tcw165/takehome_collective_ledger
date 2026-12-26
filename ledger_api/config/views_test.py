import os
import unittest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django
from decoy import Decoy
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
from ledger_user.ledger_user import LedgerUser
from stores.user_store.protocol import UserStore
from sync.ledgerly_sync.protocol import LedgerlySync


class ViewsTest(unittest.TestCase):
    def setUp(self) -> None:
        reset_app_container_for_tests()
        bind_app_container(container=prepare_app())
        self._decoy = Decoy()
        self._ledgerly = self._decoy.mock(cls=LedgerlyClient)
        self._db = self._decoy.mock(cls=LedgerDb)
        self._user_store = self._decoy.mock(cls=UserStore)
        self._ledgerly_sync = self._decoy.mock(cls=LedgerlySync)
        self._decoy.when(self._ledgerly.health()).then_return({"status": "ok"})
        self._decoy.when(
            self._ledgerly.list_transactions(limit=50, cursor=None)
        ).then_return(
            {
                "data": [
                    {
                        "id": "txn_000001",
                        "merchant": "Blue Bottle Coffee",
                    }
                ],
                "next_cursor": None,
            }
        )
        container = get_app_container()
        container.ledgerly_client.override(providers.Object(self._ledgerly))
        container.ledger_db.override(providers.Object(self._db))
        container.user_store.override(providers.Object(self._user_store))
        container.ledgerly_sync.override(providers.Object(self._ledgerly_sync))
        self._client = Client()

    def tearDown(self) -> None:
        container = get_app_container()
        container.ledgerly_client.reset_override()
        container.ledger_db.reset_override()
        container.user_store.reset_override()
        container.ledgerly_sync.reset_override()
        reset_app_container_for_tests()
        self._decoy.reset()

    def test_ping_uses_container_db_and_vendor(self) -> None:
        response = self._client.get("/api/ping")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"db": "ok", "vendor": "ok"})
        self._decoy.verify(self._db.ping(), times=1)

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
        self._decoy.verify(
            self._ledgerly.list_transactions(limit=50, cursor=None),
            times=1,
        )

    def test_sync_uses_container_sync(self) -> None:
        from datetime import datetime, timezone

        user = LedgerUser(
            user_id="user_seed",
            display_name="Seed user",
            created_at=datetime(2026, 10, 1, tzinfo=timezone.utc),
        )
        self._decoy.when(self._user_store.get_seeded_user()).then_return(user)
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
