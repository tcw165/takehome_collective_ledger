"""Monthly spend, income, and unsettled counts for one user."""

from calendar import monthrange
from datetime import date

from pydantic import BaseModel, ConfigDict


def parse_month(value: str) -> tuple[date, date]:
    """Parse ``YYYY-MM`` into inclusive start and end dates."""
    year_text, separator, month_text = value.partition("-")
    if separator != "-" or len(year_text) != 4 or len(month_text) != 2:
        raise ValueError("month must be YYYY-MM")
    try:
        year = int(year_text)
        month = int(month_text)
        last_day = monthrange(year, month)[1]
        return date(year, month, 1), date(year, month, last_day)
    except ValueError as error:
        raise ValueError("month must be YYYY-MM") from error


class CategorySpend(BaseModel):
    """Posted spend for one category after refund credits are netted."""

    model_config = ConfigDict(frozen=True)

    category: str
    spend_cents: int
    deductible_hint_cents: int | None


class MonthSummary(BaseModel):
    """Trusted month totals plus unsettled counts."""

    model_config = ConfigDict(frozen=True)

    user_id: str
    month: str
    income_cents: int
    spend_cents: int
    spend_by_category: list[CategorySpend]
    pending_count: int
    uncategorized_count: int
    unknown_purpose_count: int

    def to_api(self) -> dict[str, object]:
        """JSON body for ``GET /api/summary``."""
        return {
            "user_id": self.user_id,
            "month": self.month,
            "income_cents": self.income_cents,
            "spend_cents": self.spend_cents,
            "spend_by_category": [
                {
                    "category": row.category,
                    "spend_cents": row.spend_cents,
                    "deductible_hint_cents": row.deductible_hint_cents,
                }
                for row in self.spend_by_category
            ],
            "unsettled": {
                "pending_count": self.pending_count,
                "uncategorized_count": self.uncategorized_count,
                "unknown_purpose_count": self.unknown_purpose_count,
            },
        }
