"""Django implementation of the app database handle."""

from typing import override

from django.db import connection

from ledger_api.clients.ledger_db.protocol import LedgerDb


class DjangoLedgerDb(LedgerDb):
    """Pings Postgres through Django's default connection."""

    def __init__(
        self,
        *,
        db_connection: object | None = None,
    ) -> None:
        self._connection = connection if db_connection is None else db_connection

    @override
    def ping(self) -> None:
        with self._connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()


def provide_django_ledger_db() -> LedgerDb:
    """A database handle on Django's default Postgres connection."""
    return DjangoLedgerDb()
