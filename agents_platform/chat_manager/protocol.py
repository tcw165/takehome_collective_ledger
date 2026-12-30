"""Conversation turn protocol. Implementations live in child modules."""

from typing import Protocol, runtime_checkable

from models.agent_job.agent_job import AgentJob
from models.conversation.conversation import Conversation
from models.message.message import Message
from agents_platform.stores.messaging_store.protocol import MessagePage


@runtime_checkable
class ChatManager(Protocol):
    """Creates conversations, queues turns, and runs queued jobs."""

    def create_conversation(self, *, user_id: str, title: str) -> Conversation:
        """Open a conversation for this user."""
        ...

    def list_conversations(self, *, user_id: str) -> list[Conversation]:
        """Conversations owned by this user."""
        ...

    def get_conversation(
        self,
        *,
        user_id: str,
        conversation_id: str,
    ) -> Conversation | None:
        """One conversation, or None when it is missing."""
        ...

    def list_messages(
        self,
        *,
        user_id: str,
        conversation_id: str,
        limit: int,
        cursor: str | None,
    ) -> MessagePage:
        """One page of messages, oldest first."""
        ...

    def post_user_message(
        self,
        *,
        user_id: str,
        conversation_id: str,
        text: str,
    ) -> tuple[Message, AgentJob]:
        """Store the user message and queue an agent job."""
        ...

    def get_job_by_conversation(self, *, conversation_id: str) -> AgentJob | None:
        """The current job for this conversation."""
        ...

    def run_queued_jobs(self) -> int:
        """Run every queued job. Returns how many jobs ran."""
        ...

    def run_job(self, *, job_id: str) -> None:
        """Run one job by id. The Temporal activity calls this."""
        ...
