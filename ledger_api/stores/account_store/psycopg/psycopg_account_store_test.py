import unittest

from decoy import Decoy

from ledger_api.stores.account_store.protocol import AccountStore
from ledger_api.stores.account_store.psycopg.psycopg_account_store import (
    PsycopgAccountStore,
    provide_psycopg_account_store,
)
from models.account_kind.account_kind import AccountKind


class PsycopgAccountStoreTest(unittest.TestCase):
    def setUp(self) -> None:
        self._decoy = Decoy()
        self._cursor = self._decoy.mock(name="cursor")
        self._connection = self._decoy.mock(name="db_connection")
        self._decoy.when(self._connection.cursor()).then_return(self._cursor)
        self._decoy.when(self._cursor.__enter__()).then_return(self._cursor)
        self._store = PsycopgAccountStore(db_connection=self._connection)

    def tearDown(self) -> None:
        self._decoy.reset()

    def test_store_matches_protocol(self) -> None:
        self.assertIsInstance(self._store, AccountStore)
        self.assertIsInstance(
            provide_psycopg_account_store(db_connection=self._connection),
            AccountStore,
        )

    def test_seeded_accounts(self) -> None:
        self._decoy.when(self._cursor.fetchall()).then_return(
            [
                ("acc_card", "user_seed", "card"),
                ("acc_checking", "user_seed", "checking"),
            ]
        )
        accounts = self._store.list_accounts(user_id="user_seed")
        kinds = {account.account_id: account.kind for account in accounts}
        self.assertEqual(kinds["acc_checking"], AccountKind.checking)
        self.assertEqual(kinds["acc_card"], AccountKind.card)


if __name__ == "__main__":
    unittest.main()
