"""Psycopg implementation of the user store."""

from datetime import timezone
from typing import override

from psycopg import Connection

from ledger_api.stores.user_store.protocol import UserStore
from models.ledger_user.ledger_user import SEEDED_USER_ID, LedgerUser


class PsycopgUserStore(UserStore):
    """Reads ledger users through psycopg."""

    def __init__(
        self,
        *,
        db_connection: Connection,
    ) -> None:
        self._connection = db_connection

    @override
    def get_user(
        self,
        *,
        user_id: str,
    ) -> LedgerUser | None:
        with self._connection.cursor() as cursor:
            cursor.execute(
                """
                SELECT user_id, display_name, created_at
                FROM ledger_user
                WHERE user_id = %s
                """,
                (user_id,),
            )
            found = cursor.fetchone()
        if found is None:
            return None
        return _to_model(found)

    @override
    def get_seeded_user(self) -> LedgerUser:
        user = self.get_user(user_id=SEEDED_USER_ID)
        if user is None:
            raise LookupError("seeded user is missing")
        return user


def provide_psycopg_user_store(
    *,
    db_connection: Connection,
) -> UserStore:
    """A user store on a psycopg Postgres connection."""
    return PsycopgUserStore(db_connection=db_connection)


def _to_model(row: tuple[object, ...]) -> LedgerUser:
    created_at = row[2]
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return LedgerUser(
        user_id=str(row[0]),
        display_name=str(row[1]),
        created_at=created_at,
    )
