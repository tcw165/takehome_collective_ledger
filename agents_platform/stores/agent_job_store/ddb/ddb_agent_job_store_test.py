import unittest
from datetime import datetime, timezone

from decoy import Decoy

from models.agent_job.agent_job import AgentJob, AgentJobStatus
from models.agent_job_pointer.agent_job_pointer import AgentJobPointer
from agents_platform.stores.agent_job_store.ddb.ddb_agent_job_store import DdbAgentJobStore
from agents_platform.stores.agent_job_store.protocol import AgentJobStore


class _Table:
    def put_item(self, *, Item: dict) -> dict:
        del Item
        return {}

    def get_item(self, *, Key: dict) -> dict:
        del Key
        return {}

    def scan(self, **kwargs: object) -> dict:
        del kwargs
        return {"Items": []}


class DdbAgentJobStoreTest(unittest.TestCase):
    def test_get_job_by_conversation_follows_pointer(self) -> None:
        decoy = Decoy()
        table = decoy.mock(cls=_Table)
        job = AgentJob(
            job_id="job_1",
            conversation_id="conv_1",
            user_id="user_seed",
            status=AgentJobStatus.queued,
            from_message="msg_1",
            from_message_at=datetime(2026, 10, 2, tzinfo=timezone.utc),
            ttl=1790000000,
        )
        pointer = AgentJobPointer(
            conversation_id="conv_1",
            target_job_id="job_1",
            ttl=1790000000,
        )
        decoy.when(table.get_item(Key={"job_id": "ptr#conv_1"})).then_return(
            {"Item": pointer.to_dynamodb()}
        )
        decoy.when(table.get_item(Key={"job_id": "job_1"})).then_return(
            {"Item": job.to_dynamodb()}
        )
        store = DdbAgentJobStore(table=table)
        self.assertEqual(store.get_job_by_conversation(conversation_id="conv_1"), job)
        self.assertIsInstance(store, AgentJobStore)


if __name__ == "__main__":
    unittest.main()
