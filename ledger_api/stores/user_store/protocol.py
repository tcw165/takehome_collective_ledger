"""User store protocol."""

from typing import Protocol, runtime_checkable

from models.ledger_user.ledger_user import LedgerUser


@runtime_checkable
class UserStore(Protocol):
    """Reads ledger users."""

    def get_user(
        self,
        *,
        user_id: str,
    ) -> LedgerUser | None:
        """Return one user, or None when the user is absent."""
        ...

    def get_seeded_user(self) -> LedgerUser:
        """Return the single seeded user. Raises LookupError when missing."""
        ...
