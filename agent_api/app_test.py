import os
import unittest
from datetime import datetime, timezone
from typing import cast

os.environ.setdefault("DYNAMODB_ENDPOINT_URL", "http://127.0.0.1:8002")

from decoy import Decoy
from fastapi.testclient import TestClient
from temporalio.client import Client

from agent_api.app import create_app
from agent_api.di.container import AppContainer
from models.agent_job.agent_job import AgentJob, AgentJobStatus
from agents_platform.chat_manager.protocol import ChatManager
from agents_platform.clients.agent_job_scheduler.protocol import AgentJobScheduler
from agents_platform.clients.dynamo_db.protocol import DynamoDb
from agents_platform.clients.temporal.protocol import TemporalClient


class _FakeTemporalClient(TemporalClient):
    async def get(self) -> Client:
        return cast(Client, object())


class _RecordingScheduler(AgentJobScheduler):
    def __init__(self) -> None:
        self.started: list[tuple[str, str, str]] = []

    async def start(
        self,
        *,
        user_id: str,
        conversation_id: str,
        execution_id: str,
    ) -> None:
        self.started.append((user_id, conversation_id, execution_id))

    async def cancel(self, *, execution_id: str) -> None:
        del execution_id
from models.conversation.conversation import Conversation
from models.conversation_status.conversation_status import ConversationStatus
from models.message.message import Message, MessageRole
from agents_platform.stores.agent_user_store.protocol import AgentUserStore
from models.user.user import User


class AppTest(unittest.TestCase):
    def test_health_pings_dynamodb(self) -> None:
        decoy = Decoy()
        dynamo_db = decoy.mock(cls=DynamoDb)
        user_store = decoy.mock(cls=AgentUserStore)
        decoy.when(dynamo_db.ping()).then_return(None)
        decoy.when(user_store.get_user(user_id="user_seed")).then_return(
            User(
                user_id="user_seed",
                display_name="Seed user",
                created_at=datetime(2026, 10, 1, tzinfo=timezone.utc),
            )
        )
        container = AppContainer()
        container.dynamo_db.override(dynamo_db)
        container.agent_user_store.override(user_store)
        container.temporal_client.override(_FakeTemporalClient())
        client = TestClient(create_app(container=container))
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"dynamodb": "ok", "temporal": "ok"})
        decoy.verify(dynamo_db.ping(), times=1)

    def test_create_conversation_and_queue_a_turn(self) -> None:
        decoy = Decoy()
        dynamo_db = decoy.mock(cls=DynamoDb)
        user_store = decoy.mock(cls=AgentUserStore)
        chat_manager = decoy.mock(cls=ChatManager)
        agent_job_scheduler = _RecordingScheduler()
        user = User(
            user_id="user_seed",
            display_name="Seed user",
            created_at=datetime(2026, 10, 1, tzinfo=timezone.utc),
        )
        conversation = Conversation(
            conversation_id="conv_1",
            user_id="user_seed",
            title="Money",
            status=ConversationStatus.open,
            created_at=datetime(2026, 10, 2, tzinfo=timezone.utc),
        )
        message = Message(
            message_id="msg_1",
            conversation_id="conv_1",
            user_id="user_seed",
            role=MessageRole.user,
            text="What is my October summary?",
            created_at=datetime(2026, 10, 2, tzinfo=timezone.utc),
        )
        job = AgentJob(
            job_id="job_1",
            conversation_id="conv_1",
            user_id="user_seed",
            status=AgentJobStatus.queued,
            from_message="msg_1",
            from_message_at=datetime(2026, 10, 2, tzinfo=timezone.utc),
            ttl=1790000000,
        )
        decoy.when(user_store.get_user(user_id="user_seed")).then_return(user)
        decoy.when(user_store.get_seeded_user()).then_return(user)
        decoy.when(
            chat_manager.create_conversation(user_id="user_seed", title="Money")
        ).then_return(conversation)
        decoy.when(
            chat_manager.post_user_message(
                user_id="user_seed",
                conversation_id="conv_1",
                text="What is my October summary?",
            )
        ).then_return((message, job))
        container = AppContainer()
        container.dynamo_db.override(dynamo_db)
        container.agent_user_store.override(user_store)
        container.chat_manager.override(chat_manager)
        container.agent_job_scheduler.override(agent_job_scheduler)
        client = TestClient(create_app(container=container))
        created = client.post("/conversations", json={"title": "Money"})
        self.assertEqual(created.status_code, 200)
        self.assertEqual(created.json()["conversation_id"], "conv_1")
        posted = client.post(
            "/conversations/conv_1/messages",
            json={"text": "What is my October summary?"},
        )
        self.assertEqual(posted.status_code, 200)
        self.assertEqual(posted.json()["job"]["status"], "queued")
        decoy.verify(
            chat_manager.create_conversation(user_id="user_seed", title="Money"),
            times=1,
        )
        self.assertEqual(
            agent_job_scheduler.started,
            [("user_seed", "conv_1", "job_1")],
        )


if __name__ == "__main__":
    unittest.main()
