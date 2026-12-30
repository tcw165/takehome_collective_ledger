"""Psycopg implementation of the app database handle."""

import os
from typing import override

import psycopg

from ledger_api.clients.ledger_db.protocol import LedgerDb


class PsycopgLedgerDb(LedgerDb):
    """Pings Postgres through a psycopg connection."""

    def __init__(
        self,
        *,
        db_connection: object,
    ) -> None:
        self._connection = db_connection

    @override
    def ping(self) -> None:
        with self._connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()


def provide_psycopg_connection() -> object:
    """Open a Postgres connection from the process environment."""
    return psycopg.connect(
        host=os.environ.get("POSTGRES_HOST", "postgresdb"),
        dbname=os.environ.get("POSTGRES_DB", "ledger"),
        user=os.environ.get("POSTGRES_USER", "ledger"),
        password=os.environ.get("POSTGRES_PASSWORD", "ledger"),
        port=os.environ.get("POSTGRES_PORT", "5432"),
    )


def provide_psycopg_ledger_db(
    *,
    db_connection: object,
) -> LedgerDb:
    """A database handle on a psycopg Postgres connection."""
    return PsycopgLedgerDb(db_connection=db_connection)
