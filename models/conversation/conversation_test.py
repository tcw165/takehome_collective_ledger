import unittest
from datetime import datetime, timezone

from models.conversation.conversation import Conversation
from models.conversation_status.conversation_status import ConversationStatus


class ConversationTest(unittest.TestCase):
    def test_round_trip_dynamodb(self) -> None:
        conversation = Conversation(
            conversation_id="conv_1",
            user_id="user_seed",
            title="October money",
            status=ConversationStatus.open,
            created_at=datetime(2026, 10, 2, tzinfo=timezone.utc),
        )
        item = conversation.to_dynamodb()
        self.assertEqual(item["PK"], "CONV#conv_1")
        self.assertEqual(item["SK"], "METADATA")
        self.assertEqual(item["conversation_user_uuid"], "user_seed")
        restored = Conversation.from_dynamodb(item)
        self.assertEqual(restored, conversation)


if __name__ == "__main__":
    unittest.main()
