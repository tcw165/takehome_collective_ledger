"""Account kind for a user's ledger accounts."""

from enum import Enum


class AccountKind(str, Enum):
    """Checking or card."""

    checking = "checking"
    card = "card"


def parse_account_kind(value: str) -> AccountKind:
    """Parse an account kind string.

    Raises ValueError when the string is not checking or card.
    """
    return AccountKind(value)
