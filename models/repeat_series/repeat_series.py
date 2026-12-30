"""A detected recurring charge series."""

from pydantic import BaseModel, ConfigDict


class RepeatSeries(BaseModel):
    """Charges that look like the same repeating bill."""

    model_config = ConfigDict(frozen=True)

    recurring_series_id: str
    account_id: str
    merchant: str
    amount_cents: int
    transaction_ids: list[str]
    cadence: str

    def to_api(self) -> dict[str, object]:
        """JSON body for one series on ``GET /api/repeats``."""
        return {
            "recurring_series_id": self.recurring_series_id,
            "account_id": self.account_id,
            "merchant": self.merchant,
            "amount_cents": self.amount_cents,
            "transaction_ids": list(self.transaction_ids),
            "cadence": self.cadence,
        }
