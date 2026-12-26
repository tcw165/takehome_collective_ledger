"""Create the Agent Database tables on DynamoDB Local or AWS DynamoDB."""

from typing import Any


TABLE_NAMES = ("user", "conversation", "agent_job")


def create_tables(*, client: Any) -> list[str]:
    """Create missing agent tables. Existing tables stay in place.

    Returns the table names that exist after this call.
    """
    existing = set(client.list_tables().get("TableNames", []))
    if "user" not in existing:
        client.create_table(
            TableName="user",
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
            ],
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
    if "conversation" not in existing:
        client.create_table(
            TableName="conversation",
            AttributeDefinitions=[
                {"AttributeName": "PK", "AttributeType": "S"},
                {"AttributeName": "SK", "AttributeType": "S"},
                {"AttributeName": "conversation_user_uuid", "AttributeType": "S"},
                {"AttributeName": "created_at", "AttributeType": "S"},
            ],
            KeySchema=[
                {"AttributeName": "PK", "KeyType": "HASH"},
                {"AttributeName": "SK", "KeyType": "RANGE"},
            ],
            GlobalSecondaryIndexes=[
                {
                    "IndexName": "conversation_user_uuid",
                    "KeySchema": [
                        {"AttributeName": "conversation_user_uuid", "KeyType": "HASH"},
                        {"AttributeName": "created_at", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                }
            ],
            BillingMode="PAY_PER_REQUEST",
        )
    if "agent_job" not in existing:
        client.create_table(
            TableName="agent_job",
            AttributeDefinitions=[
                {"AttributeName": "job_id", "AttributeType": "S"},
            ],
            KeySchema=[
                {"AttributeName": "job_id", "KeyType": "HASH"},
            ],
            BillingMode="PAY_PER_REQUEST",
        )
    waiter_names = [name for name in TABLE_NAMES]
    for name in waiter_names:
        client.get_waiter("table_exists").wait(TableName=name)
    return list(client.list_tables().get("TableNames", []))
