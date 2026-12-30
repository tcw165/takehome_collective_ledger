"""Checking or card movement for one month."""

from pydantic import BaseModel, ConfigDict

from models.account_kind.account_kind import AccountKind


class AccountMonth(BaseModel):
    """Posted and pending movement on one account for one month."""

    model_config = ConfigDict(frozen=True)

    account_id: str
    kind: AccountKind
    posted_in_cents: int
    posted_out_cents: int
    pending_out_cents: int

    def to_api(self) -> dict[str, object]:
        """JSON body for one account on ``GET /api/accounts``."""
        return {
            "account_id": self.account_id,
            "kind": self.kind.value,
            "posted_in_cents": self.posted_in_cents,
            "posted_out_cents": self.posted_out_cents,
            "pending_out_cents": self.pending_out_cents,
        }
