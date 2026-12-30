"""One page of ledger transactions."""

from pydantic import BaseModel, ConfigDict

from models.ledger_transaction.ledger_transaction import LedgerTransaction


DEFAULT_PAGE_LIMIT = 50
MAX_PAGE_LIMIT = 100


class TransactionPage(BaseModel):
    """One page of ledger transactions, newest posted_on first."""

    model_config = ConfigDict(frozen=True)

    transactions: list[LedgerTransaction]
    next_cursor: str | None
