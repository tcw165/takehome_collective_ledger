import unittest
from datetime import datetime, timezone
from typing import cast

from decoy import Decoy
from psycopg import Connection

from ledger_api.stores.user_store.protocol import UserStore
from ledger_api.stores.user_store.psycopg.psycopg_user_store import (
    PsycopgUserStore,
    provide_psycopg_user_store,
)
from models.ledger_user.ledger_user import SEEDED_USER_ID


class PsycopgUserStoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self._decoy = Decoy()
        self._cursor = self._decoy.mock(name="cursor")
        self._connection = self._decoy.mock(name="db_connection")
        self._decoy.when(self._connection.cursor()).then_return(self._cursor)
        self._decoy.when(self._cursor.__enter__()).then_return(self._cursor)
        self._store = PsycopgUserStore(
            db_connection=cast(Connection, self._connection),
        )

    def tearDown(self) -> None:
        self._decoy.reset()

    def test_store_matches_protocol(self) -> None:
        self.assertIsInstance(self._store, UserStore)
        self.assertIsInstance(
            provide_psycopg_user_store(
                db_connection=cast(Connection, self._connection),
            ),
            UserStore,
        )

    def test_seeded_user_exists(self) -> None:
        self._decoy.when(self._cursor.fetchone()).then_return(
            (
                SEEDED_USER_ID,
                "Seed user",
                datetime(2026, 10, 1, tzinfo=timezone.utc),
            )
        )
        user = self._store.get_seeded_user()
        self.assertEqual(user.user_id, SEEDED_USER_ID)
        self.assertEqual(user.display_name, "Seed user")
        self.assertEqual(user.created_at.tzinfo, timezone.utc)


if __name__ == "__main__":
    unittest.main()
