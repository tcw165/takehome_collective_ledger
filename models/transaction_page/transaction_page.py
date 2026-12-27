"""One page of ledger transactions."""

from dataclasses import dataclass

from models.ledger_transaction.ledger_transaction import LedgerTransaction


DEFAULT_PAGE_LIMIT = 50
MAX_PAGE_LIMIT = 100


@dataclass(frozen=True)
class TransactionPage:
    """One page of ledger transactions, newest posted_on first."""

    transactions: list[LedgerTransaction]
    next_cursor: str | None
