import unittest

from models.conversation_status.conversation_status import (
    ConversationStatus,
    parse_conversation_status,
)


class ConversationStatusTest(unittest.TestCase):
    def test_parse_open(self) -> None:
        self.assertEqual(parse_conversation_status("OPEN"), ConversationStatus.open)

    def test_unknown_status_raises(self) -> None:
        with self.assertRaises(ValueError):
            parse_conversation_status("RESTRICTED")


if __name__ == "__main__":
    unittest.main()
