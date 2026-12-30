import unittest

from decoy import Decoy

from agents_platform.clients.agent_job_scheduler.protocol import AgentJobScheduler


class AgentJobSchedulerProtocolTest(unittest.TestCase):
    def test_decoy_matches_protocol(self) -> None:
        decoy = Decoy()
        scheduler = decoy.mock(cls=AgentJobScheduler)
        self.assertIsInstance(scheduler, AgentJobScheduler)


if __name__ == "__main__":
    unittest.main()
