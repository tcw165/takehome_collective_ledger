import unittest

from decoy import Decoy

from agents_platform.stores.messaging_store.protocol import MessagePage, MessagingStore


class MessagingStoreProtocolTest(unittest.TestCase):
    def test_decoy_matches_protocol(self) -> None:
        decoy = Decoy()
        store = decoy.mock(cls=MessagingStore)
        decoy.when(
            store.list_messages(
                user_id="user_seed",
                conversation_id="conv_1",
                limit=50,
                cursor=None,
            )
        ).then_return(MessagePage(messages=[], next_cursor=None))
        page = store.list_messages(
            user_id="user_seed",
            conversation_id="conv_1",
            limit=50,
            cursor=None,
        )
        self.assertEqual(page.messages, [])
        self.assertIsInstance(store, MessagingStore)


if __name__ == "__main__":
    unittest.main()
