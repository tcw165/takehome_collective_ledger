import unittest
from datetime import datetime, timezone

from models.agent_job.agent_job import AgentJob, AgentJobStatus


class AgentJobTest(unittest.TestCase):
    def test_round_trip_dynamodb(self) -> None:
        job = AgentJob(
            job_id="job_1",
            conversation_id="conv_1",
            user_id="user_seed",
            status=AgentJobStatus.queued,
            from_message="msg_1",
            from_message_at=datetime(2026, 10, 2, 12, 0, tzinfo=timezone.utc),
            ttl=1790000000,
        )
        restored = AgentJob.from_dynamodb(job.to_dynamodb())
        self.assertEqual(restored, job)
        self.assertFalse(job.status.is_ended())
        self.assertTrue(AgentJobStatus.completed.is_ended())


if __name__ == "__main__":
    unittest.main()
