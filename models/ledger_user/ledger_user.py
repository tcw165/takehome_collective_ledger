"""A user who owns ledger accounts and transactions."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


SEEDED_USER_ID = "user_seed"


class LedgerUser(BaseModel):
    """One user of the ledger app."""

    model_config = ConfigDict(frozen=True)

    user_id: str
    display_name: str
    created_at: datetime
