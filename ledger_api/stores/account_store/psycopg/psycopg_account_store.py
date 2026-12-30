"""Psycopg implementation of the account store."""

from typing import override

from ledger_api.stores.account_store.protocol import AccountStore
from models.account_kind.account_kind import parse_account_kind
from models.ledger_account.ledger_account import LedgerAccount


class PsycopgAccountStore(AccountStore):
    """Reads ledger accounts through psycopg."""

    def __init__(
        self,
        *,
        db_connection: object,
    ) -> None:
        self._connection = db_connection

    @override
    def list_accounts(
        self,
        *,
        user_id: str,
    ) -> list[LedgerAccount]:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT account_id, user_id, kind
                FROM ledger_account
                WHERE user_id = %s
                ORDER BY account_id
                """,
                (user_id,),
            )
            rows = cursor.fetchall()
        return [_to_model(row) for row in rows]

    @override
    def get_account(
        self,
        *,
        account_id: str,
    ) -> LedgerAccount | None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT account_id, user_id, kind
                FROM ledger_account
                WHERE account_id = %s
                """,
                (account_id,),
            )
            found = cursor.fetchone()
        if found is None:
            return None
        return _to_model(found)


def provide_psycopg_account_store(
    *,
    db_connection: object,
) -> AccountStore:
    """An account store on a psycopg Postgres connection."""
    return PsycopgAccountStore(db_connection=db_connection)


def _to_model(row: tuple[object, ...]) -> LedgerAccount:
    return LedgerAccount(
        account_id=str(row[0]),
        user_id=str(row[1]),
        kind=parse_account_kind(str(row[2])),
    )
