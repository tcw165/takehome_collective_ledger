import unittest

from models.agent_job_pointer.agent_job_pointer import AgentJobPointer


class AgentJobPointerTest(unittest.TestCase):
    def test_round_trip_dynamodb(self) -> None:
        pointer = AgentJobPointer(
            conversation_id="conv_1",
            target_job_id="job_1",
            ttl=1790000000,
        )
        item = pointer.to_dynamodb()
        self.assertEqual(item["job_id"], "ptr#conv_1")
        restored = AgentJobPointer.from_dynamodb(item)
        self.assertEqual(restored, pointer)


if __name__ == "__main__":
    unittest.main()
