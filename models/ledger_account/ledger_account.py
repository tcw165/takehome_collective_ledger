"""A checking or card account owned by a user."""

from pydantic import BaseModel, ConfigDict

from models.account_kind.account_kind import AccountKind


SEEDED_CHECKING_ACCOUNT_ID = "acc_checking"
SEEDED_CARD_ACCOUNT_ID = "acc_card"


class LedgerAccount(BaseModel):
    """One account that Ledgerly rows belong to."""

    model_config = ConfigDict(frozen=True)

    account_id: str
    user_id: str
    kind: AccountKind
