"""One chat message stored in the conversation table."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict


SCHEMA_VERSION = 1


class MessageRole(str, Enum):
    """Who sent a message."""

    user = "user"
    ai_agent = "ai_agent"
    system = "system"


class Message(BaseModel):
    """One stored chat message."""

    model_config = ConfigDict(frozen=True)

    message_id: str
    conversation_id: str
    user_id: str
    role: MessageRole
    text: str
    created_at: datetime

    def sort_key(self) -> str:
        """Dynamo sort key. ``created_at`` orders the page."""
        return f"MSG#{self.created_at.isoformat()}#{self.message_id}"

    def to_dynamodb(self) -> dict[str, Any]:
        """Message item for the DynamoDB ``conversation`` table."""
        return {
            "PK": f"CONV#{self.conversation_id}",
            "SK": self.sort_key(),
            "user_id": self.user_id,
            "conversation_id": self.conversation_id,
            "message_id": self.message_id,
            "created_at": self.created_at.isoformat(),
            "schema_version": SCHEMA_VERSION,
            "message_json": {
                "message_id": self.message_id,
                "conversation_id": self.conversation_id,
                "user_id": self.user_id,
                "role": self.role.value,
                "text": self.text,
                "created_at": self.created_at.isoformat(),
            },
        }

    @classmethod
    def from_dynamodb(cls, item: dict[str, Any]) -> "Message":
        """Parse a conversation message item."""
        payload = item["message_json"]
        return cls(
            message_id=str(payload["message_id"]),
            conversation_id=str(payload["conversation_id"]),
            user_id=str(payload["user_id"]),
            role=MessageRole(str(payload["role"])),
            text=str(payload["text"]),
            created_at=datetime.fromisoformat(str(payload["created_at"])),
        )
