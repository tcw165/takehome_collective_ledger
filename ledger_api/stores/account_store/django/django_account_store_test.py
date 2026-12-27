import os
import unittest

os.environ["DJANGO_SETTINGS_MODULE"] = "ledger_api.config.settings_sqlite"

import django
from decoy import Decoy
from django.core.management import call_command

django.setup()

from models.account_kind.account_kind import AccountKind
from ledger_api.clients.ledger_db.protocol import LedgerDb
from ledger_api.stores.account_store.django.django_account_store import DjangoAccountStore
from ledger_api.stores.account_store.protocol import AccountStore


class DjangoAccountStoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        call_command("migrate", verbosity=0, interactive=False)

    def setUp(self) -> None:
        decoy = Decoy()
        ledger_db = decoy.mock(cls=LedgerDb)
        self._store = DjangoAccountStore(ledger_db=ledger_db)

    def test_store_matches_protocol(self) -> None:
        self.assertIsInstance(self._store, AccountStore)

    def test_seeded_accounts(self) -> None:
        accounts = self._store.list_accounts(user_id="user_seed")
        kinds = {account.account_id: account.kind for account in accounts}
        self.assertEqual(kinds["acc_checking"], AccountKind.checking)
        self.assertEqual(kinds["acc_card"], AccountKind.card)


if __name__ == "__main__":
    unittest.main()
