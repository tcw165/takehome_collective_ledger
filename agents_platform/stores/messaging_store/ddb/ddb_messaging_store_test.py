import unittest
from datetime import datetime, timezone

from decoy import Decoy

from models.conversation.conversation import Conversation
from models.conversation_status.conversation_status import ConversationStatus
from agents_platform.stores.messaging_store.ddb.ddb_messaging_store import DdbMessagingStore
from agents_platform.stores.messaging_store.protocol import MessagingStore


class _Table:
    def put_item(self, *, Item: dict) -> dict:
        del Item
        return {}

    def get_item(self, *, Key: dict) -> dict:
        del Key
        return {}

    def query(self, **kwargs: object) -> dict:
        del kwargs
        return {}


class DdbMessagingStoreTest(unittest.TestCase):
    def test_create_skips_existing_conversation(self) -> None:
        decoy = Decoy()
        table = decoy.mock(cls=_Table)
        conversation = Conversation(
            conversation_id="conv_1",
            user_id="user_seed",
            title="October",
            status=ConversationStatus.open,
            created_at=datetime(2026, 10, 2, tzinfo=timezone.utc),
        )
        decoy.when(
            table.get_item(Key={"PK": "CONV#conv_1", "SK": "METADATA"})
        ).then_return({"Item": conversation.to_dynamodb()})
        store = DdbMessagingStore(table=table)
        store.create_conversation(user_id="user_seed", conversation=conversation)
        self.assertIsInstance(store, MessagingStore)
        decoy.verify(
            table.get_item(Key={"PK": "CONV#conv_1", "SK": "METADATA"}),
            times=1,
        )


if __name__ == "__main__":
    unittest.main()
