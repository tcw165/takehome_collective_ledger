"""A Ledgerly row cached for a user, plus app-owned money fields."""

from datetime import date, datetime, timezone

from pydantic import BaseModel, ConfigDict

from models.business_purpose.business_purpose import BusinessPurpose
from models.category.category import Category, parse_category
from models.direction.direction import Direction, parse_direction
from models.transaction_status.transaction_status import (
    TransactionStatus,
    parse_transaction_status,
)


def parse_posted_on(value: str) -> date:
    """Parse a contract ``posted_on`` date string ``YYYY-MM-DD``."""
    return date.fromisoformat(value)


def parse_updated_at(value: str) -> datetime:
    """Parse a contract ``updated_at`` ISO 8601 UTC timestamp."""
    normalized = value.replace("Z", "+00:00")
    parsed = datetime.fromisoformat(normalized)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


class LedgerTransaction(BaseModel):
    """One Ledgerly row cached for a user, plus app-owned money fields."""

    model_config = ConfigDict(frozen=True)

    transaction_id: str
    user_id: str
    account_id: str
    posted_on: date
    amount_cents: int
    direction: Direction
    currency: str
    merchant: str
    category: Category | None
    description: str
    status: TransactionStatus
    updated_at: datetime
    business_purpose: BusinessPurpose
    refund_of_id: str | None
    recurring_series_id: str | None
    synced_at: datetime

    def to_api(self) -> dict[str, object]:
        """JSON body for the ledger HTTP API.

        ``posted_on`` is ``YYYY-MM-DD``. ``updated_at`` and ``synced_at`` are
        ISO 8601 UTC.
        """
        return {
            "id": self.transaction_id,
            "user_id": self.user_id,
            "account_id": self.account_id,
            "posted_on": self.posted_on.isoformat(),
            "amount_cents": self.amount_cents,
            "direction": self.direction.value,
            "currency": self.currency,
            "merchant": self.merchant,
            "category": None if self.category is None else self.category.value,
            "description": self.description,
            "status": self.status.value,
            "updated_at": _format_utc(self.updated_at),
            "business_purpose": self.business_purpose.value,
            "refund_of_id": self.refund_of_id,
            "recurring_series_id": self.recurring_series_id,
            "synced_at": _format_utc(self.synced_at),
        }


def parse_ledgerly_transaction(
    *,
    user_id: str,
    row: dict[str, object],
    synced_at: datetime,
    business_purpose: BusinessPurpose = BusinessPurpose.unknown,
    refund_of_id: str | None = None,
    recurring_series_id: str | None = None,
) -> LedgerTransaction:
    """Build a ledger row from a Ledgerly transaction object."""
    category_value = row["category"]
    if category_value is not None and not isinstance(category_value, str):
        raise TypeError("category must be a string or null")
    return LedgerTransaction(
        transaction_id=str(row["id"]),
        user_id=user_id,
        account_id=str(row["account_id"]),
        posted_on=parse_posted_on(str(row["posted_on"])),
        amount_cents=int(row["amount_cents"]),
        direction=parse_direction(str(row["direction"])),
        currency=str(row["currency"]),
        merchant=str(row["merchant"]),
        category=parse_category(category_value),
        description=str(row["description"]),
        status=parse_transaction_status(str(row["status"])),
        updated_at=parse_updated_at(str(row["updated_at"])),
        business_purpose=business_purpose,
        refund_of_id=refund_of_id,
        recurring_series_id=recurring_series_id,
        synced_at=synced_at,
    )


def _format_utc(value: datetime) -> str:
    utc_value = value.astimezone(timezone.utc)
    return utc_value.isoformat().replace("+00:00", "Z")
