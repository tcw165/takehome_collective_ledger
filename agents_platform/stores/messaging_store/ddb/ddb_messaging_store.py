"""DynamoDB implementation of the messaging store."""

from typing import Any, override

from models.conversation.conversation import Conversation
from models.message.message import Message
from agents_platform.stores.messaging_store.protocol import MessagePage, MessagingStore


class DdbMessagingStore(MessagingStore):
    """Reads and writes the ``conversation`` table."""

    def __init__(self, *, table: Any) -> None:
        self._table = table

    @override
    def create_conversation(self, *, user_id: str, conversation: Conversation) -> None:
        if conversation.user_id != user_id:
            raise ValueError("conversation user_id does not match")
        existing = self.get_conversation(
            user_id=user_id,
            conversation_id=conversation.conversation_id,
        )
        if existing is not None:
            return
        self._table.put_item(Item=conversation.to_dynamodb())

    @override
    def get_conversation(
        self,
        *,
        user_id: str,
        conversation_id: str,
    ) -> Conversation | None:
        response = self._table.get_item(
            Key={"PK": f"CONV#{conversation_id}", "SK": "METADATA"}
        )
        item = response.get("Item")
        if item is None:
            return None
        conversation = Conversation.from_dynamodb(item)
        if conversation.user_id != user_id:
            return None
        return conversation

    @override
    def list_conversations(self, *, user_id: str) -> list[Conversation]:
        response = self._table.query(
            IndexName="conversation_user_uuid",
            KeyConditionExpression="conversation_user_uuid = :user_id",
            ExpressionAttributeValues={":user_id": user_id},
        )
        return [
            Conversation.from_dynamodb(item)
            for item in response.get("Items", [])
            if item.get("SK") == "METADATA"
        ]

    @override
    def append_message(
        self,
        *,
        user_id: str,
        conversation_id: str,
        message: Message,
    ) -> None:
        if message.user_id != user_id or message.conversation_id != conversation_id:
            raise ValueError("message does not belong to this conversation")
        self._table.put_item(Item=message.to_dynamodb())

    @override
    def list_messages(
        self,
        *,
        user_id: str,
        conversation_id: str,
        limit: int,
        cursor: str | None,
    ) -> MessagePage:
        del user_id
        kwargs: dict[str, Any] = {
            "KeyConditionExpression": "PK = :pk AND begins_with(SK, :prefix)",
            "ExpressionAttributeValues": {
                ":pk": f"CONV#{conversation_id}",
                ":prefix": "MSG#",
            },
            "Limit": limit,
            "ScanIndexForward": True,
        }
        if cursor is not None:
            kwargs["ExclusiveStartKey"] = {
                "PK": f"CONV#{conversation_id}",
                "SK": cursor,
            }
        response = self._table.query(**kwargs)
        messages = [Message.from_dynamodb(item) for item in response.get("Items", [])]
        last_key = response.get("LastEvaluatedKey")
        next_cursor = None if last_key is None else str(last_key["SK"])
        return MessagePage(messages=messages, next_cursor=next_cursor)


def provide_ddb_messaging_store(*, table: Any) -> MessagingStore:
    """A messaging store on the DynamoDB conversation table."""
    return DdbMessagingStore(table=table)
