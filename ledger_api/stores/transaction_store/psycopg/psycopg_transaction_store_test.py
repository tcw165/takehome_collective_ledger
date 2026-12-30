import unittest
from datetime import date, datetime, timezone

from decoy import Decoy

from ledger_api.stores.transaction_store.protocol import TransactionStore
from ledger_api.stores.transaction_store.psycopg.psycopg_transaction_store import (
    PsycopgTransactionStore,
    provide_psycopg_transaction_store,
)
from models.business_purpose.business_purpose import BusinessPurpose
from models.category.category import Category
from models.direction.direction import Direction
from models.ledger_transaction.ledger_transaction import LedgerTransaction
from models.transaction_status.transaction_status import TransactionStatus


class _RecordingCursor:
    """Records SQL so the upsert contract can be checked without Postgres."""

    def __init__(self) -> None:
        self.statements: list[str] = []
        self.rowcount = 1
        self._fetchone: tuple[object, ...] | None = None

    def __enter__(self) -> "_RecordingCursor":
        return self

    def __exit__(
        self,
        exc_type: object,
        exc: object,
        traceback: object,
    ) -> None:
        del exc_type, exc, traceback

    def execute(
        self,
        sql: str,
        params: tuple[object, ...] | None = None,
    ) -> None:
        del params
        self.statements.append(sql)

    def fetchone(self) -> tuple[object, ...] | None:
        return self._fetchone


class _RecordingConnection:
    def __init__(self, cursor: _RecordingCursor) -> None:
        self._cursor = cursor
        self.commits = 0

    def cursor(self) -> _RecordingCursor:
        return self._cursor

    def commit(self) -> None:
        self.commits += 1


def _row() -> LedgerTransaction:
    return LedgerTransaction(
        transaction_id="txn_000001",
        user_id="user_seed",
        account_id="acc_checking",
        posted_on=date(2026, 10, 28),
        amount_cents=1000,
        direction=Direction.debit,
        currency="USD",
        merchant="Shop",
        category=Category.meals,
        description="Test",
        status=TransactionStatus.posted,
        updated_at=datetime(2026, 10, 28, 12, 0, tzinfo=timezone.utc),
        business_purpose=BusinessPurpose.unknown,
        refund_of_id=None,
        recurring_series_id=None,
        synced_at=datetime(2026, 10, 29, 12, 0, tzinfo=timezone.utc),
    )


def _db_row() -> tuple[object, ...]:
    return (
        "txn_000001",
        "user_seed",
        "acc_checking",
        date(2026, 10, 28),
        1000,
        "debit",
        "USD",
        "Shop",
        "meals",
        "Test",
        "posted",
        datetime(2026, 10, 28, 12, 0, tzinfo=timezone.utc),
        "business",
        None,
        None,
        datetime(2026, 10, 29, 12, 0, tzinfo=timezone.utc),
    )


class PsycopgTransactionStoreTest(unittest.TestCase):
    def test_store_matches_protocol(self) -> None:
        decoy = Decoy()
        connection = decoy.mock(name="db_connection")
        store = PsycopgTransactionStore(db_connection=connection)
        self.assertIsInstance(store, TransactionStore)
        self.assertIsInstance(
            provide_psycopg_transaction_store(db_connection=connection),
            TransactionStore,
        )

    def test_upsert_leaves_app_owned_columns_out_of_conflict_update(self) -> None:
        cursor = _RecordingCursor()
        connection = _RecordingConnection(cursor)
        store = PsycopgTransactionStore(db_connection=connection)
        store.upsert_from_ledgerly(user_id="user_seed", row=_row())
        conflict_sql = cursor.statements[0].split("ON CONFLICT", maxsplit=1)[1]
        self.assertNotIn("business_purpose", conflict_sql)
        self.assertNotIn("refund_of_id", conflict_sql)
        self.assertNotIn("recurring_series_id", conflict_sql)
        self.assertEqual(connection.commits, 1)

    def test_get_transaction_maps_row(self) -> None:
        cursor = _RecordingCursor()
        cursor._fetchone = _db_row()
        store = PsycopgTransactionStore(db_connection=_RecordingConnection(cursor))
        stored = store.get_transaction(
            user_id="user_seed",
            transaction_id="txn_000001",
        )
        self.assertIsNotNone(stored)
        assert stored is not None
        self.assertEqual(stored.transaction_id, "txn_000001")
        self.assertEqual(stored.business_purpose, BusinessPurpose.business)
        self.assertEqual(stored.updated_at.tzinfo, timezone.utc)


if __name__ == "__main__":
    unittest.main()
