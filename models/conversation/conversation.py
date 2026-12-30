"""One chat thread owned by a user. Stored in DynamoDB."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from models.conversation_status.conversation_status import (
    ConversationStatus,
    parse_conversation_status,
)


SCHEMA_VERSION = 1


class Conversation(BaseModel):
    """One chat thread owned by a user. Stored in DynamoDB."""

    model_config = ConfigDict(frozen=True)

    conversation_id: str
    user_id: str
    title: str
    status: ConversationStatus
    created_at: datetime

    def to_dynamodb(self) -> dict[str, Any]:
        """Metadata item for the DynamoDB ``conversation`` table."""
        return {
            "PK": f"CONV#{self.conversation_id}",
            "SK": "METADATA",
            "conversation_user_uuid": self.user_id,
            "user_id": self.user_id,
            "conversation_id": self.conversation_id,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "schema_version": SCHEMA_VERSION,
            "conversation_json": {
                "conversation_id": self.conversation_id,
                "user_id": self.user_id,
                "title": self.title,
                "status": self.status.value,
                "created_at": self.created_at.isoformat(),
            },
        }

    @classmethod
    def from_dynamodb(cls, item: dict[str, Any]) -> "Conversation":
        """Parse a conversation metadata item."""
        payload = item["conversation_json"]
        return cls(
            conversation_id=str(payload["conversation_id"]),
            user_id=str(payload["user_id"]),
            title=str(payload["title"]),
            status=parse_conversation_status(str(payload["status"])),
            created_at=datetime.fromisoformat(str(payload["created_at"])),
        )
