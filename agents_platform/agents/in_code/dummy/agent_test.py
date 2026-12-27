import unittest

from agents_platform.agent_runner.protocol import AgentRunner
from agents_platform.agents.in_code.dummy.agent import DummyAgent, provide_dummy_agent


class DummyAgentTest(unittest.TestCase):
    def test_reply_is_fixed(self) -> None:
        agent = provide_dummy_agent()
        self.assertIsInstance(agent, AgentRunner)
        self.assertIsInstance(agent, DummyAgent)
        self.assertEqual(
            agent.run_turn(user_text="hello"),
            "The money guide is not wired yet.",
        )


if __name__ == "__main__":
    unittest.main()
