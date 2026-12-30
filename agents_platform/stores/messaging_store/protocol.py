"""Conversation and message store protocol."""

from typing import Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict

from models.conversation.conversation import Conversation
from models.message.message import Message


class MessagePage(BaseModel):
    """One page of messages, oldest first."""

    model_config = ConfigDict(frozen=True)

    messages: list[Message]
    next_cursor: str | None


@runtime_checkable
class MessagingStore(Protocol):
    """Reads and writes conversations and messages in DynamoDB."""

    def create_conversation(self, *, user_id: str, conversation: Conversation) -> None:
        """Store a conversation. A second create for the same id does nothing."""
        ...

    def get_conversation(
        self,
        *,
        user_id: str,
        conversation_id: str,
    ) -> Conversation | None:
        """The stored conversation, or None when it has not been created."""
        ...

    def list_conversations(self, *, user_id: str) -> list[Conversation]:
        """Conversations owned by this user."""
        ...

    def append_message(
        self,
        *,
        user_id: str,
        conversation_id: str,
        message: Message,
    ) -> None:
        """Append one message to the conversation."""
        ...

    def list_messages(
        self,
        *,
        user_id: str,
        conversation_id: str,
        limit: int,
        cursor: str | None,
    ) -> MessagePage:
        """List one page of messages, oldest first."""
        ...
