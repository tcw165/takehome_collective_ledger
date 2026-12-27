"""DynamoDB implementation of the agent user store."""

from typing import Any, override

from agents_platform.stores.agent_user_store.protocol import AgentUserStore
from models.user.user import User


class DdbAgentUserStore(AgentUserStore):
    """Reads and writes the ``user`` table."""

    def __init__(self, *, table: Any) -> None:
        self._table = table

    @override
    def put_user(self, user: User) -> None:
        self._table.put_item(Item=user.to_dynamodb())

    @override
    def get_user(self, *, user_id: str) -> User | None:
        response = self._table.get_item(Key={"PK": f"USER#{user_id}", "SK": "METADATA"})
        item = response.get("Item")
        if item is None:
            return None
        return User.from_dynamodb(item)

    @override
    def get_seeded_user(self) -> User:
        user = self.get_user(user_id="user_seed")
        if user is None:
            raise LookupError("seeded user is missing")
        return user


def provide_ddb_agent_user_store(*, table: Any) -> AgentUserStore:
    """An agent user store on the DynamoDB user table."""
    return DdbAgentUserStore(table=table)
