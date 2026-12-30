"""Chat manager that stores turns in DynamoDB and runs the agent."""

import time
import uuid
from datetime import datetime, timezone
from typing import override

from models.agent_job.agent_job import AgentJob, AgentJobStatus
from models.agent_job_pointer.agent_job_pointer import AgentJobPointer
from agents_platform.agent_runner.protocol import AgentRunner
from agents_platform.chat_manager.protocol import ChatManager
from models.conversation.conversation import Conversation
from models.conversation_status.conversation_status import ConversationStatus
from models.message.message import Message, MessageRole
from agents_platform.stores.agent_job_store.protocol import AgentJobStore
from agents_platform.stores.messaging_store.protocol import MessagePage, MessagingStore

_JOB_TTL_SECONDS = 7 * 24 * 3600


class StoreChatManager(ChatManager):
    """Conversation turns backed by messaging and job stores."""

    def __init__(
        self,
        *,
        messaging_store: MessagingStore,
        agent_job_store: AgentJobStore,
        agent_runner: AgentRunner,
    ) -> None:
        self._messaging_store = messaging_store
        self._agent_job_store = agent_job_store
        self._agent_runner = agent_runner

    @override
    def create_conversation(self, *, user_id: str, title: str) -> Conversation:
        conversation = Conversation(
            conversation_id=f"conv_{uuid.uuid4().hex}",
            user_id=user_id,
            title=title,
            status=ConversationStatus.open,
            created_at=datetime.now(timezone.utc),
        )
        self._messaging_store.create_conversation(
            user_id=user_id,
            conversation=conversation,
        )
        return conversation

    @override
    def list_conversations(self, *, user_id: str) -> list[Conversation]:
        return self._messaging_store.list_conversations(user_id=user_id)

    @override
    def get_conversation(
        self,
        *,
        user_id: str,
        conversation_id: str,
    ) -> Conversation | None:
        return self._messaging_store.get_conversation(
            user_id=user_id,
            conversation_id=conversation_id,
        )

    @override
    def list_messages(
        self,
        *,
        user_id: str,
        conversation_id: str,
        limit: int,
        cursor: str | None,
    ) -> MessagePage:
        return self._messaging_store.list_messages(
            user_id=user_id,
            conversation_id=conversation_id,
            limit=limit,
            cursor=cursor,
        )

    @override
    def post_user_message(
        self,
        *,
        user_id: str,
        conversation_id: str,
        text: str,
    ) -> tuple[Message, AgentJob]:
        conversation = self.get_conversation(
            user_id=user_id,
            conversation_id=conversation_id,
        )
        if conversation is None:
            raise LookupError("conversation not found")
        now = datetime.now(timezone.utc)
        message = Message(
            message_id=f"msg_{uuid.uuid4().hex}",
            conversation_id=conversation_id,
            user_id=user_id,
            role=MessageRole.user,
            text=text,
            created_at=now,
        )
        self._messaging_store.append_message(
            user_id=user_id,
            conversation_id=conversation_id,
            message=message,
        )
        ttl = int(time.time()) + _JOB_TTL_SECONDS
        job = AgentJob(
            job_id=f"job_{uuid.uuid4().hex}",
            conversation_id=conversation_id,
            user_id=user_id,
            status=AgentJobStatus.queued,
            from_message=message.message_id,
            from_message_at=now,
            ttl=ttl,
        )
        self._agent_job_store.put_job(job)
        self._agent_job_store.put_pointer(
            AgentJobPointer(
                conversation_id=conversation_id,
                target_job_id=job.job_id,
                ttl=ttl,
            )
        )
        return message, job

    @override
    def get_job_by_conversation(self, *, conversation_id: str) -> AgentJob | None:
        return self._agent_job_store.get_job_by_conversation(
            conversation_id=conversation_id,
        )

    @override
    def run_queued_jobs(self) -> int:
        ran = 0
        for job in self._agent_job_store.list_queued_jobs():
            self._run_job(job)
            ran += 1
        return ran

    @override
    def run_job(self, *, job_id: str) -> None:
        job = self._agent_job_store.get_job(job_id=job_id)
        if job is None:
            raise LookupError(job_id)
        self._run_job(job)

    def _run_job(self, job: AgentJob) -> None:
        running = AgentJob(
            job_id=job.job_id,
            conversation_id=job.conversation_id,
            user_id=job.user_id,
            status=AgentJobStatus.running,
            from_message=job.from_message,
            from_message_at=job.from_message_at,
            ttl=job.ttl,
        )
        self._agent_job_store.put_job(running)
        ended = AgentJobStatus.failed
        try:
            page = self._messaging_store.list_messages(
                user_id=job.user_id,
                conversation_id=job.conversation_id,
                limit=100,
                cursor=None,
            )
            user_text = _latest_user_text(page.messages, job.from_message)
            reply = self._agent_runner.run_turn(user_text=user_text)
            assistant = Message(
                message_id=f"msg_{uuid.uuid4().hex}",
                conversation_id=job.conversation_id,
                user_id=job.user_id,
                role=MessageRole.ai_agent,
                text=reply,
                created_at=datetime.now(timezone.utc),
            )
            self._messaging_store.append_message(
                user_id=job.user_id,
                conversation_id=job.conversation_id,
                message=assistant,
            )
            ended = AgentJobStatus.completed
        except Exception:
            ended = AgentJobStatus.failed
        finally:
            self._agent_job_store.put_job(
                AgentJob(
                    job_id=job.job_id,
                    conversation_id=job.conversation_id,
                    user_id=job.user_id,
                    status=ended,
                    from_message=job.from_message,
                    from_message_at=job.from_message_at,
                    ttl=job.ttl,
                )
            )


def provide_store_chat_manager(
    *,
    messaging_store: MessagingStore,
    agent_job_store: AgentJobStore,
    agent_runner: AgentRunner,
) -> ChatManager:
    """A chat manager on the process stores and runner."""
    return StoreChatManager(
        messaging_store=messaging_store,
        agent_job_store=agent_job_store,
        agent_runner=agent_runner,
    )


def _latest_user_text(messages: list[Message], from_message: str) -> str:
    for message in messages:
        if message.message_id == from_message:
            return message.text
    for message in reversed(messages):
        if message.role == MessageRole.user:
            return message.text
    raise LookupError("queued job has no user message")
