import os
import unittest

import boto3

from agents_platform.schema.tables import TABLE_NAMES, create_tables


class TablesTest(unittest.TestCase):
    def test_create_tables_against_dynamodb_local(self) -> None:
        endpoint_url = os.environ.get("DYNAMODB_ENDPOINT_URL")
        if not endpoint_url:
            self.skipTest("DYNAMODB_ENDPOINT_URL is unset")
        client = boto3.client(
            "dynamodb",
            endpoint_url=endpoint_url,
            region_name="us-east-1",
            aws_access_key_id="dummy",
            aws_secret_access_key="dummy",
        )
        names = create_tables(client=client)
        for table_name in TABLE_NAMES:
            self.assertIn(table_name, names)
        user_table = client.describe_table(TableName="user")["Table"]
        key_names = [entry["AttributeName"] for entry in user_table["KeySchema"]]
        self.assertEqual(key_names, ["PK", "SK"])
        conversation = client.describe_table(TableName="conversation")["Table"]
        index_names = [
            entry["IndexName"] for entry in conversation.get("GlobalSecondaryIndexes", [])
        ]
        self.assertIn("conversation_user_uuid", index_names)
        job_table = client.describe_table(TableName="agent_job")["Table"]
        job_keys = [entry["AttributeName"] for entry in job_table["KeySchema"]]
        self.assertEqual(job_keys, ["job_id"])


if __name__ == "__main__":
    unittest.main()
