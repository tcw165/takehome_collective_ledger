import os
import unittest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ledger_api.config.settings")

import django

django.setup()

from ledger_api.di.container import prepare_app
from ledger_api.di.deps import (
    bind_app_container,
    get_app_container,
    reset_app_container_for_tests,
)
from ledger_api.clients.ledger_db.protocol import LedgerDb
from ledger_api.clients.ledgerly.protocol import LedgerlyClient
from ledger_api.money.money_query.protocol import MoneyQuery
from ledger_api.sync.ledgerly_sync.protocol import LedgerlySync


class ContainerTest(unittest.TestCase):
    def setUp(self) -> None:
        reset_app_container_for_tests()
        bind_app_container(container=prepare_app())

    def tearDown(self) -> None:
        reset_app_container_for_tests()

    def test_prepare_app_builds_singletons(self) -> None:
        container = prepare_app()
        first_client = container.ledgerly_client()
        second_client = container.ledgerly_client()
        first_db = container.ledger_db()
        second_db = container.ledger_db()
        self.assertIs(first_client, second_client)
        self.assertIs(first_db, second_db)
        self.assertIsInstance(first_client, LedgerlyClient)
        self.assertIsInstance(first_db, LedgerDb)
        self.assertIsInstance(container.ledgerly_sync(), LedgerlySync)
        self.assertIsInstance(container.money_query(), MoneyQuery)

    def test_django_ready_binds_container(self) -> None:
        container = get_app_container()
        self.assertIsInstance(container.ledgerly_client(), LedgerlyClient)
        self.assertIsInstance(container.ledger_db(), LedgerDb)


if __name__ == "__main__":
    unittest.main()
