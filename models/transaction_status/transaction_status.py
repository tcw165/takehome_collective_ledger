"""Transaction status from the Ledgerly contract."""

from enum import Enum


class TransactionStatus(str, Enum):
    """Pending rows can later post with the same id."""

    pending = "pending"
    posted = "posted"


def parse_transaction_status(value: str) -> TransactionStatus:
    """Parse a contract status string.

    Raises ValueError when the string is not pending or posted.
    """
    return TransactionStatus(value)
