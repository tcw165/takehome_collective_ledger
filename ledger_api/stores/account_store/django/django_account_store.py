"""Django implementation of the account store."""

from typing import override

from models.account_kind.account_kind import parse_account_kind
from ledger_api.clients.ledger_db.protocol import LedgerDb
from models.ledger_account.ledger_account import LedgerAccount
from ledger_api.stores.account_store.protocol import AccountStore


class DjangoAccountStore(AccountStore):
    """Reads ledger accounts through Django."""

    def __init__(
        self,
        *,
        ledger_db: LedgerDb,
    ) -> None:
        self._ledger_db = ledger_db

    @override
    def list_accounts(
        self,
        *,
        user_id: str,
    ) -> list[LedgerAccount]:
        from ledger_api.ledger.models import LedgerAccountRow

        rows = LedgerAccountRow.objects.filter(user_id=user_id).order_by("account_id")
        return [_to_model(row) for row in rows]

    @override
    def get_account(
        self,
        *,
        account_id: str,
    ) -> LedgerAccount | None:
        from ledger_api.ledger.models import LedgerAccountRow

        found = LedgerAccountRow.objects.filter(account_id=account_id).first()
        if found is None:
            return None
        return _to_model(found)


def provide_django_account_store(
    *,
    ledger_db: LedgerDb,
) -> AccountStore:
    """An account store on the process ledger database."""
    return DjangoAccountStore(ledger_db=ledger_db)


def _to_model(row: object) -> LedgerAccount:
    return LedgerAccount(
        account_id=row.account_id,
        user_id=row.user_id,
        kind=parse_account_kind(row.kind),
    )
