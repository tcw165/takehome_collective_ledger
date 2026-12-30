"""An agent user stored in DynamoDB. The id matches the ledger user id."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


SCHEMA_VERSION = 1


class User(BaseModel):
    """One chat user. ``user_id`` is the same value as the ledger user id."""

    model_config = ConfigDict(frozen=True)

    user_id: str
    display_name: str
    created_at: datetime

    def to_dynamodb(self) -> dict[str, Any]:
        """Item for the DynamoDB ``user`` table."""
        return {
            "PK": f"USER#{self.user_id}",
            "SK": "METADATA",
            "user_id": self.user_id,
            "schema_version": SCHEMA_VERSION,
            "user_json": {
                "user_id": self.user_id,
                "display_name": self.display_name,
                "created_at": self.created_at.isoformat(),
            },
        }

    @classmethod
    def from_dynamodb(cls, item: dict[str, Any]) -> "User":
        """Parse a ``user`` table item."""
        payload = item["user_json"]
        return cls(
            user_id=str(payload["user_id"]),
            display_name=str(payload["display_name"]),
            created_at=datetime.fromisoformat(str(payload["created_at"])),
        )
