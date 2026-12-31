"""Transaction store protocol.

Callers page with ``limit`` and ``cursor``. Implementations live in child
modules and depend on this protocol.
"""

from datetime import date
from typing import Protocol, runtime_checkable

from models.business_purpose.business_purpose import BusinessPurpose
from models.category.category import Category
from models.category_filter.category_filter import CategoryFilterOptions
from models.ledger_transaction.ledger_transaction import LedgerTransaction
from models.transaction_page.transaction_page import TransactionPage
from models.transaction_status.transaction_status import TransactionStatus


@runtime_checkable
class TransactionStore(Protocol):
    """Reads and writes cached ledger transactions."""

    def upsert_from_ledgerly(
        self,
        *,
        user_id: str,
        row: LedgerTransaction,
    ) -> None:
        """Insert or update vendor fields. App-owned fields stay in place."""
        ...

    def get_transaction(
        self,
        *,
        user_id: str,
        transaction_id: str,
    ) -> LedgerTransaction | None:
        """Return one cached row, or None when it is absent."""
        ...

    def list_transactions(
        self,
        *,
        user_id: str,
        limit: int,
        cursor: str | None,
        categories: list[Category],
        include_uncategorized: bool,
        posted_from: date | None,
        posted_to: date | None,
        account_id: str | None,
        status: TransactionStatus | None,
    ) -> TransactionPage:
        """Return one page.

        ``cursor`` is the previous ``next_cursor``, or None for the first page.
        ``next_cursor`` is None on the last page. Empty ``categories`` and
        ``include_uncategorized`` False means no category filter. Otherwise
        rows match any selected category, including uncategorized.
        """
        ...

    def list_categories(
        self,
        *,
        user_id: str,
    ) -> CategoryFilterOptions:
        """Return distinct categories registered for the user."""
        ...

    def list_all_for_user(
        self,
        *,
        user_id: str,
    ) -> list[LedgerTransaction]:
        """Return every cached row for the user, newest posted_on first."""
        ...

    def set_business_purpose(
        self,
        *,
        user_id: str,
        transaction_id: str,
        business_purpose: BusinessPurpose,
    ) -> LedgerTransaction | None:
        """Set the app-owned business purpose. None when the row is absent."""
        ...

    def set_refund_of_id(
        self,
        *,
        user_id: str,
        transaction_id: str,
        refund_of_id: str,
    ) -> LedgerTransaction | None:
        """Link a refund credit to the original debit. None when absent."""
        ...

    def set_recurring_series_id(
        self,
        *,
        user_id: str,
        transaction_id: str,
        recurring_series_id: str | None,
    ) -> LedgerTransaction | None:
        """Set or clear the recurring series id. None when the row is absent."""
        ...
