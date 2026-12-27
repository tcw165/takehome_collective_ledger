"""A checking or card account owned by a user."""

from dataclasses import dataclass

from models.account_kind.account_kind import AccountKind


SEEDED_CHECKING_ACCOUNT_ID = "acc_checking"
SEEDED_CARD_ACCOUNT_ID = "acc_card"


@dataclass(frozen=True)
class LedgerAccount:
    """One account that Ledgerly rows belong to."""

    account_id: str
    user_id: str
    kind: AccountKind
