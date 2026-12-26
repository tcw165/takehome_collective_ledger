import os
import unittest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from di.container import prepare_app
from di.deps import (
    bind_app_container,
    get_app_container,
    reset_app_container_for_tests,
)
from clients.ledger_db.protocol import LedgerDb
from clients.ledgerly.protocol import LedgerlyClient
from money.money_query.protocol import MoneyQuery
from sync.ledgerly_sync.protocol import LedgerlySync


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
