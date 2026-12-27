import unittest
from datetime import datetime, timezone

from decoy import Decoy

from models.agent_job.agent_job import AgentJob, AgentJobStatus
from agents_platform.stores.agent_job_store.protocol import AgentJobStore


class AgentJobStoreProtocolTest(unittest.TestCase):
    def test_decoy_matches_protocol(self) -> None:
        decoy = Decoy()
        store = decoy.mock(cls=AgentJobStore)
        job = AgentJob(
            job_id="job_1",
            conversation_id="conv_1",
            user_id="user_seed",
            status=AgentJobStatus.queued,
            from_message="msg_1",
            from_message_at=datetime(2026, 10, 2, tzinfo=timezone.utc),
            ttl=1790000000,
        )
        decoy.when(store.get_job(job_id="job_1")).then_return(job)
        self.assertEqual(store.get_job(job_id="job_1"), job)
        self.assertIsInstance(store, AgentJobStore)


if __name__ == "__main__":
    unittest.main()
