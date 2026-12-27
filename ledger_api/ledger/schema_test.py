import os
import unittest

os.environ["DJANGO_SETTINGS_MODULE"] = "ledger_api.config.settings_sqlite"

import django
from django.core.management import call_command
from django.db import connection
from django.db.migrations.loader import MigrationLoader

django.setup()


class LedgerSchemaTest(unittest.TestCase):
    def test_migrate_creates_tables_and_seed_rows(self) -> None:
        loader = MigrationLoader(connection, ignore_no_migrations=True)
        loader.load_disk()
        self.assertIn(("ledger_data", "0001_initial"), loader.disk_migrations)
        self.assertIn(
            ("ledger_data", "0002_seed_user_and_accounts"),
            loader.disk_migrations,
        )
        call_command("migrate", verbosity=0, interactive=False)
        tables = set(connection.introspection.table_names())
        self.assertIn("ledger_user", tables)
        self.assertIn("ledger_account", tables)
        self.assertIn("ledger_transaction", tables)
        with connection.cursor() as cursor:
            cursor.execute("SELECT user_id, display_name FROM ledger_user")
            users = cursor.fetchall()
            cursor.execute(
                "SELECT account_id, user_id, kind FROM ledger_account ORDER BY account_id"
            )
            accounts = cursor.fetchall()
        self.assertEqual(users, [("user_seed", "Seed user")])
        self.assertEqual(
            accounts,
            [
                ("acc_card", "user_seed", "card"),
                ("acc_checking", "user_seed", "checking"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
