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


class ViewsTest(unittest.TestCase):
    def setUp(self) -> None:
        reset_app_container_for_tests()
        bind_app_container(container=prepare_app())
        self._decoy = Decoy()
        self._ledgerly = self._decoy.mock(cls=LedgerlyClient)
        self._db = self._decoy.mock(cls=LedgerDb)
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
        self._client = Client()

    def tearDown(self) -> None:
        container = get_app_container()
        container.ledgerly_client.reset_override()
        container.ledger_db.reset_override()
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


if __name__ == "__main__":
    unittest.main()
