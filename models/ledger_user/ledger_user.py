"""A user who owns ledger accounts and transactions."""

from dataclasses import dataclass
from datetime import datetime


SEEDED_USER_ID = "user_seed"


@dataclass(frozen=True)
class LedgerUser:
    """One user of the ledger app."""

    user_id: str
    display_name: str
    created_at: datetime
