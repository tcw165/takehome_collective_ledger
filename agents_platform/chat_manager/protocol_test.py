import unittest

from decoy import Decoy

from agents_platform.chat_manager.protocol import ChatManager


class ChatManagerProtocolTest(unittest.TestCase):
    def test_decoy_matches_protocol(self) -> None:
        decoy = Decoy()
        manager = decoy.mock(cls=ChatManager)
        decoy.when(manager.run_queued_jobs()).then_return(0)
        self.assertEqual(manager.run_queued_jobs(), 0)
        self.assertIsInstance(manager, ChatManager)


if __name__ == "__main__":
    unittest.main()
