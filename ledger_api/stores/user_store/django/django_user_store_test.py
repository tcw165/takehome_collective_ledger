import os
import unittest

os.environ["DJANGO_SETTINGS_MODULE"] = "ledger_api.config.settings_sqlite"

import django
from decoy import Decoy
from django.core.management import call_command

django.setup()

from ledger_api.clients.ledger_db.protocol import LedgerDb
from models.ledger_user.ledger_user import SEEDED_USER_ID
from ledger_api.stores.user_store.django.django_user_store import DjangoUserStore
from ledger_api.stores.user_store.protocol import UserStore


class DjangoUserStoreTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        call_command("migrate", verbosity=0, interactive=False)

    def setUp(self) -> None:
        decoy = Decoy()
        ledger_db = decoy.mock(cls=LedgerDb)
        self._store = DjangoUserStore(ledger_db=ledger_db)

    def test_store_matches_protocol(self) -> None:
        self.assertIsInstance(self._store, UserStore)

    def test_seeded_user_exists(self) -> None:
        user = self._store.get_seeded_user()
        self.assertEqual(user.user_id, SEEDED_USER_ID)
        self.assertEqual(user.display_name, "Seed user")


if __name__ == "__main__":
    unittest.main()
