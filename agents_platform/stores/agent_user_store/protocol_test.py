import unittest
from datetime import datetime, timezone

from decoy import Decoy

from agents_platform.stores.agent_user_store.protocol import AgentUserStore
from models.user.user import User


class AgentUserStoreProtocolTest(unittest.TestCase):
    def test_decoy_matches_protocol(self) -> None:
        decoy = Decoy()
        store = decoy.mock(cls=AgentUserStore)
        user = User(
            user_id="user_seed",
            display_name="Seed user",
            created_at=datetime(2026, 10, 1, tzinfo=timezone.utc),
        )
        decoy.when(store.get_seeded_user()).then_return(user)
        self.assertEqual(store.get_seeded_user().user_id, "user_seed")
        self.assertIsInstance(store, AgentUserStore)


if __name__ == "__main__":
    unittest.main()
