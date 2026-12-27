import os
import unittest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "ledger_api.config.settings")

import django
from decoy import Decoy

django.setup()

from ledger_api.clients.ledger_db.django.django_ledger_db import DjangoLedgerDb, provide_django_ledger_db
from ledger_api.clients.ledger_db.protocol import LedgerDb


class DjangoLedgerDbTest(unittest.TestCase):
    def setUp(self) -> None:
        self._decoy = Decoy()

    def tearDown(self) -> None:
        self._decoy.reset()

    def test_django_db_matches_protocol(self) -> None:
        connection = self._decoy.mock(name="db_connection")
        db = DjangoLedgerDb(db_connection=connection)
        self.assertIsInstance(db, LedgerDb)
        self.assertIsInstance(provide_django_ledger_db(), LedgerDb)

    def test_ping_runs_select_one(self) -> None:
        cursor = self._decoy.mock(name="cursor")
        connection = self._decoy.mock(name="db_connection")
        self._decoy.when(connection.cursor()).then_return(cursor)
        self._decoy.when(cursor.__enter__()).then_return(cursor)
        self._decoy.when(cursor.fetchone()).then_return((1,))
        db = DjangoLedgerDb(db_connection=connection)
        db.ping()
        self._decoy.verify(cursor.execute("SELECT 1"), times=1)


if __name__ == "__main__":
    unittest.main()
