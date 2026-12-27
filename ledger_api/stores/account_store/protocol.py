"""Account store protocol."""

from typing import Protocol, runtime_checkable

from models.ledger_account.ledger_account import LedgerAccount


@runtime_checkable
class AccountStore(Protocol):
    """Reads ledger accounts for a user."""

    def list_accounts(
        self,
        *,
        user_id: str,
    ) -> list[LedgerAccount]:
        """Return the user's accounts."""
        ...

    def get_account(
        self,
        *,
        account_id: str,
    ) -> LedgerAccount | None:
        """Return one account, or None when it is absent."""
        ...
