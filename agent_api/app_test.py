import os
import unittest
from datetime import datetime, timezone

os.environ.setdefault("DYNAMODB_ENDPOINT_URL", "http://127.0.0.1:8002")

from decoy import Decoy
from fastapi.testclient import TestClient

from app import create_app
from clients.dynamo_db.protocol import DynamoDb
from agent_di.container import AppContainer
from stores.agent_user_store.protocol import AgentUserStore
from user.user import User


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
        client = TestClient(create_app(container=container))
        response = client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"dynamodb": "ok"})
        decoy.verify(dynamo_db.ping(), times=1)


if __name__ == "__main__":
    unittest.main()
