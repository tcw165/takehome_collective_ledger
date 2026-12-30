import unittest

from decoy import Decoy

from ledger_api.clients.ledger_db.protocol import LedgerDb
from ledger_api.clients.ledger_db.psycopg.psycopg_ledger_db import (
    PsycopgLedgerDb,
    provide_psycopg_ledger_db,
)


class PsycopgLedgerDbTest(unittest.TestCase):
    def setUp(self) -> None:
        self._decoy = Decoy()

    def tearDown(self) -> None:
        self._decoy.reset()

    def test_psycopg_db_matches_protocol(self) -> None:
        connection = self._decoy.mock(name="db_connection")
        db = PsycopgLedgerDb(db_connection=connection)
        self.assertIsInstance(db, LedgerDb)
        self.assertIsInstance(
            provide_psycopg_ledger_db(db_connection=connection),
            LedgerDb,
        )

    def test_ping_runs_select_one(self) -> None:
        cursor = self._decoy.mock(name="cursor")
        connection = self._decoy.mock(name="db_connection")
        self._decoy.when(connection.cursor()).then_return(cursor)
        self._decoy.when(cursor.__enter__()).then_return(cursor)
        self._decoy.when(cursor.fetchone()).then_return((1,))
        db = PsycopgLedgerDb(db_connection=connection)
        db.ping()
        self._decoy.verify(cursor.execute("SELECT 1"), times=1)


if __name__ == "__main__":
    unittest.main()
