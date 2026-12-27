"""boto3 implementation of the DynamoDB client."""

from typing import Any, override

import boto3

from agents_platform.clients.dynamo_db.protocol import DynamoDb


class BotoDynamoDb(DynamoDb):
    """DynamoDB Local or AWS DynamoDB through boto3."""

    def __init__(self, *, endpoint_url: str) -> None:
        self._resource = boto3.resource(
            "dynamodb",
            endpoint_url=endpoint_url,
            region_name="us-east-1",
            aws_access_key_id="dummy",
            aws_secret_access_key="dummy",
        )
        self._client = self._resource.meta.client

    @override
    def ping(self) -> None:
        self._client.list_tables(Limit=1)

    @override
    def table(self, table_name: str) -> Any:
        return self._resource.Table(table_name)


def provide_boto_dynamo_db(*, endpoint_url: str) -> DynamoDb:
    """A DynamoDB client for this endpoint."""
    return BotoDynamoDb(endpoint_url=endpoint_url)
