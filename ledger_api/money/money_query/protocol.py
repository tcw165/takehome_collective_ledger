"""Money query protocol.

Reads cached ledger rows and returns month, account, repeat, and safe-to-spend
views. Implementations live in child modules and depend on this protocol.
"""

from typing import Protocol, runtime_checkable

from account_month.account_month import AccountMonth
from month_summary.month_summary import MonthSummary
from repeat_series.repeat_series import RepeatSeries
from safe_to_spend.safe_to_spend import SafeToSpend


@runtime_checkable
class MoneyQuery(Protocol):
    """Derives money-gap reads from the ledger store."""

    def month_summary(self, *, user_id: str, month: str) -> MonthSummary:
        """Return trusted month totals and unsettled counts."""
        ...

    def account_months(self, *, user_id: str, month: str) -> list[AccountMonth]:
        """Return checking and card movement for the month."""
        ...

    def repeats(self, *, user_id: str) -> list[RepeatSeries]:
        """Return detected recurring series."""
        ...

    def safe_to_spend(self, *, user_id: str, month: str) -> SafeToSpend:
        """Return flow-based safe-to-spend with caveats."""
        ...

    def link_detected_fields(self, *, user_id: str) -> None:
        """Persist detected refund links and repeat series ids when empty."""
        ...
