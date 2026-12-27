"""Django implementation of the user store."""

from datetime import timezone
from typing import override

from ledger_api.clients.ledger_db.protocol import LedgerDb
from models.ledger_user.ledger_user import SEEDED_USER_ID, LedgerUser
from ledger_api.stores.user_store.protocol import UserStore


class DjangoUserStore(UserStore):
    """Reads ledger users through Django."""

    def __init__(
        self,
        *,
        ledger_db: LedgerDb,
    ) -> None:
        self._ledger_db = ledger_db

    @override
    def get_user(
        self,
        *,
        user_id: str,
    ) -> LedgerUser | None:
        from ledger_api.ledger.models import LedgerUserRow

        found = LedgerUserRow.objects.filter(user_id=user_id).first()
        if found is None:
            return None
        return _to_model(found)

    @override
    def get_seeded_user(self) -> LedgerUser:
        user = self.get_user(user_id=SEEDED_USER_ID)
        if user is None:
            raise LookupError("seeded user is missing")
        return user


def provide_django_user_store(
    *,
    ledger_db: LedgerDb,
) -> UserStore:
    """A user store on the process ledger database."""
    return DjangoUserStore(ledger_db=ledger_db)


def _to_model(row: object) -> LedgerUser:
    created_at = row.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return LedgerUser(
        user_id=row.user_id,
        display_name=row.display_name,
        created_at=created_at,
    )
