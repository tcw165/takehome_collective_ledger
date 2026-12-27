import unittest
from datetime import datetime, timezone

from models.user.user import User


class UserTest(unittest.TestCase):
    def test_round_trip_dynamodb(self) -> None:
        user = User(
            user_id="user_seed",
            display_name="Seed user",
            created_at=datetime(2026, 10, 1, tzinfo=timezone.utc),
        )
        item = user.to_dynamodb()
        self.assertEqual(item["PK"], "USER#user_seed")
        self.assertEqual(item["SK"], "METADATA")
        restored = User.from_dynamodb(item)
        self.assertEqual(restored, user)


if __name__ == "__main__":
    unittest.main()
