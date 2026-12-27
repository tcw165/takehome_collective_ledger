import unittest
from datetime import datetime, timezone

from decoy import Decoy

from agents_platform.stores.agent_user_store.ddb.ddb_agent_user_store import DdbAgentUserStore
from agents_platform.stores.agent_user_store.protocol import AgentUserStore
from models.user.user import User


class _Table:
    def put_item(self, *, Item: dict) -> dict:
        del Item
        return {}

    def get_item(self, *, Key: dict) -> dict:
        del Key
        return {}


class DdbAgentUserStoreTest(unittest.TestCase):
    def test_get_user_returns_none_when_absent(self) -> None:
        decoy = Decoy()
        table = decoy.mock(cls=_Table)
        decoy.when(
            table.get_item(Key={"PK": "USER#user_seed", "SK": "METADATA"})
        ).then_return({})
        store = DdbAgentUserStore(table=table)
        self.assertIsNone(store.get_user(user_id="user_seed"))
        self.assertIsInstance(store, AgentUserStore)

    def test_put_and_get_round_trip(self) -> None:
        decoy = Decoy()
        table = decoy.mock(cls=_Table)
        user = User(
            user_id="user_seed",
            display_name="Seed user",
            created_at=datetime(2026, 10, 1, tzinfo=timezone.utc),
        )
        decoy.when(
            table.get_item(Key={"PK": "USER#user_seed", "SK": "METADATA"})
        ).then_return({"Item": user.to_dynamodb()})
        store = DdbAgentUserStore(table=table)
        store.put_user(user)
        self.assertEqual(store.get_user(user_id="user_seed"), user)


if __name__ == "__main__":
    unittest.main()
