"""Money direction from the Ledgerly contract."""

from enum import Enum


class Direction(str, Enum):
    """Money out or money in. Matches CONTRACT.md."""

    debit = "debit"
    credit = "credit"


def parse_direction(value: str) -> Direction:
    """Parse a contract direction string.

    Raises ValueError when the string is not debit or credit.
    """
    return Direction(value)
