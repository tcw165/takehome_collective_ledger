"""App-owned business purpose for a ledger transaction."""

from enum import Enum


class BusinessPurpose(str, Enum):
    """Whether the user has marked the row as business or personal."""

    unknown = "unknown"
    business = "business"
    personal = "personal"


def parse_business_purpose(value: str) -> BusinessPurpose:
    """Parse a business purpose string.

    Raises ValueError when the string is not a known purpose.
    """
    return BusinessPurpose(value)
