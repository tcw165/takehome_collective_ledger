import unittest
from datetime import datetime, timezone

from decoy import Decoy

from models.agent_job.agent_job import AgentJob, AgentJobStatus
from models.agent_job_pointer.agent_job_pointer import AgentJobPointer
from agents_platform.agent_runner.protocol import AgentRunner
from agents_platform.chat_manager.store.store_chat_manager import StoreChatManager
from models.conversation.conversation import Conversation
from models.conversation_status.conversation_status import ConversationStatus
from models.message.message import Message, MessageRole
from agents_platform.stores.agent_job_store.protocol import AgentJobStore
from agents_platform.stores.messaging_store.protocol import MessagePage, MessagingStore


class _MemoryMessagingStore(MessagingStore):
    def __init__(self) -> None:
        self.conversations: dict[str, Conversation] = {}
        self.messages: dict[str, list[Message]] = {}

    def create_conversation(self, *, user_id: str, conversation: Conversation) -> None:
        del user_id
        self.conversations[conversation.conversation_id] = conversation
        self.messages.setdefault(conversation.conversation_id, [])

    def get_conversation(
        self,
        *,
        user_id: str,
        conversation_id: str,
    ) -> Conversation | None:
        conversation = self.conversations.get(conversation_id)
        if conversation is None or conversation.user_id != user_id:
            return None
        return conversation

    def list_conversations(self, *, user_id: str) -> list[Conversation]:
        return [
            conversation
            for conversation in self.conversations.values()
            if conversation.user_id == user_id
        ]

    def append_message(
        self,
        *,
        user_id: str,
        conversation_id: str,
        message: Message,
    ) -> None:
        del user_id
        self.messages.setdefault(conversation_id, []).append(message)

    def list_messages(
        self,
        *,
        user_id: str,
        conversation_id: str,
        limit: int,
        cursor: str | None,
    ) -> MessagePage:
        del user_id, cursor
        rows = self.messages.get(conversation_id, [])[:limit]
        return MessagePage(messages=rows, next_cursor=None)


class _MemoryAgentJobStore(AgentJobStore):
    def __init__(self) -> None:
        self.jobs: dict[str, AgentJob] = {}
        self.pointers: dict[str, AgentJobPointer] = {}

    def put_job(self, agent_job: AgentJob) -> None:
        self.jobs[agent_job.job_id] = agent_job

    def get_job(self, *, job_id: str) -> AgentJob | None:
        return self.jobs.get(job_id)

    def put_pointer(self, pointer: AgentJobPointer) -> None:
        self.pointers[pointer.conversation_id] = pointer

    def get_job_by_conversation(self, *, conversation_id: str) -> AgentJob | None:
        pointer = self.pointers.get(conversation_id)
        if pointer is None:
            return None
        return self.jobs.get(pointer.target_job_id)

    def list_queued_jobs(self) -> list[AgentJob]:
        return [
            job
            for job in self.jobs.values()
            if job.status == AgentJobStatus.queued
        ]


class StoreChatManagerTest(unittest.TestCase):
    def test_post_then_run_writes_the_assistant_reply(self) -> None:
        decoy = Decoy()
        agent_runner = decoy.mock(cls=AgentRunner)
        decoy.when(
            agent_runner.run_turn(user_text="What is my October summary?")
        ).then_return("Income is $8500.00.")
        messaging_store = _MemoryMessagingStore()
        agent_job_store = _MemoryAgentJobStore()
        manager = StoreChatManager(
            messaging_store=messaging_store,
            agent_job_store=agent_job_store,
            agent_runner=agent_runner,
        )
        conversation = manager.create_conversation(user_id="user_seed", title="Money")
        manager.post_user_message(
            user_id="user_seed",
            conversation_id=conversation.conversation_id,
            text="What is my October summary?",
        )
        job = manager.get_job_by_conversation(
            conversation_id=conversation.conversation_id,
        )
        self.assertIsNotNone(job)
        assert job is not None
        manager.run_job(job_id=job.job_id)
        page = manager.list_messages(
            user_id="user_seed",
            conversation_id=conversation.conversation_id,
            limit=10,
            cursor=None,
        )
        self.assertEqual(page.messages[-1].role, MessageRole.ai_agent)
        self.assertEqual(page.messages[-1].text, "Income is $8500.00.")
        job = manager.get_job_by_conversation(
            conversation_id=conversation.conversation_id,
        )
        self.assertIsNotNone(job)
        assert job is not None
        self.assertEqual(job.status, AgentJobStatus.completed)
        decoy.verify(
            agent_runner.run_turn(user_text="What is my October summary?"),
            times=1,
        )

    def test_create_conversation_stores_the_row(self) -> None:
        decoy = Decoy()
        agent_runner = decoy.mock(cls=AgentRunner)
        manager = StoreChatManager(
            messaging_store=_MemoryMessagingStore(),
            agent_job_store=_MemoryAgentJobStore(),
            agent_runner=agent_runner,
        )
        conversation = manager.create_conversation(
            user_id="user_seed",
            title="Money",
        )
        self.assertEqual(conversation.user_id, "user_seed")
        self.assertEqual(conversation.status, ConversationStatus.open)
        stored = manager.get_conversation(
            user_id="user_seed",
            conversation_id=conversation.conversation_id,
        )
        self.assertEqual(stored, conversation)


if __name__ == "__main__":
    unittest.main()
