"""Known ledger categories. None on a row means uncategorized."""

from enum import Enum


class Category(str, Enum):
    """Known ledger categories. None on the row means uncategorized."""

    meals = "meals"
    income = "income"
    software = "software"
    travel = "travel"


def parse_category(value: str | None) -> Category | None:
    """Parse a vendor category string.

    ``None`` stays uncategorized. An unknown string raises ValueError so
    sync fails until the enum grows.
    """
    if value is None:
        return None
    return Category(value)
