"""Flow-based safe-to-spend for one month."""

from pydantic import BaseModel, ConfigDict


class SafeToSpend(BaseModel):
    """Income minus trusted spend, pending, and repeats, with caveats."""

    model_config = ConfigDict(frozen=True)

    user_id: str
    month: str
    income_cents: int
    spend_cents: int
    pending_out_cents: int
    repeat_cents: int
    meals_half_hint_cents: int
    safe_to_spend_cents: int
    caveats: list[str]

    def to_api(self) -> dict[str, object]:
        """JSON body for ``GET /api/safe-to-spend``."""
        return {
            "user_id": self.user_id,
            "month": self.month,
            "income_cents": self.income_cents,
            "spend_cents": self.spend_cents,
            "pending_out_cents": self.pending_out_cents,
            "repeat_cents": self.repeat_cents,
            "meals_half_hint_cents": self.meals_half_hint_cents,
            "safe_to_spend_cents": self.safe_to_spend_cents,
            "caveats": list(self.caveats),
        }
