import unittest
from datetime import datetime, timezone

from models.message.message import Message, MessageRole


class MessageTest(unittest.TestCase):
    def test_round_trip_dynamodb(self) -> None:
        message = Message(
            message_id="msg_1",
            conversation_id="conv_1",
            user_id="user_seed",
            role=MessageRole.user,
            text="What is safe to spend in October?",
            created_at=datetime(2026, 10, 2, 12, 0, tzinfo=timezone.utc),
        )
        item = message.to_dynamodb()
        self.assertEqual(item["PK"], "CONV#conv_1")
        self.assertTrue(str(item["SK"]).startswith("MSG#"))
        restored = Message.from_dynamodb(item)
        self.assertEqual(restored, message)


if __name__ == "__main__":
    unittest.main()
