import os
import unittest

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from clients.ledger_db.django.django_ledger_db import DjangoLedgerDb, provide_django_ledger_db
from clients.ledger_db.protocol import LedgerDb


class _FakeCursor:
    def __init__(self) -> None:
        self.statements: list[str] = []

    def execute(self, sql: str) -> None:
        self.statements.append(sql)

    def fetchone(self) -> tuple[int]:
        return (1,)

    def __enter__(self) -> "_FakeCursor":
        return self

    def __exit__(
        self,
        exc_type: object,
        exc: object,
        traceback: object,
    ) -> None:
        del exc_type, exc, traceback


class _FakeConnection:
    def __init__(self) -> None:
        self.cursor_obj = _FakeCursor()

    def cursor(self) -> _FakeCursor:
        return self.cursor_obj


class DjangoLedgerDbTest(unittest.TestCase):
    def test_django_db_matches_protocol(self) -> None:
        fake = _FakeConnection()
        db = DjangoLedgerDb(db_connection=fake)
        self.assertIsInstance(db, LedgerDb)
        self.assertIsInstance(provide_django_ledger_db(), LedgerDb)

    def test_ping_runs_select_one(self) -> None:
        fake = _FakeConnection()
        db = DjangoLedgerDb(db_connection=fake)
        db.ping()
        self.assertEqual(fake.cursor_obj.statements, ["SELECT 1"])


if __name__ == "__main__":
    unittest.main()
