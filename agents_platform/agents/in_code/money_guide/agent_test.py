import unittest

from decoy import Decoy

from agents_platform.agent_runner.protocol import AgentRunner
from agents_platform.agent_tools.ledger_tools.ledger_tools import LedgerTools
from agents_platform.agents.in_code.money_guide.agent import (
    MoneyGuideAgent,
    StubMoneyGuide,
    load_money_guide_prompt,
    provide_money_guide,
)
from agents_platform.clients.ledger_api.protocol import LedgerApi
from agents_platform.clients.openai.protocol import OpenAiChat


class MoneyGuideAgentTest(unittest.TestCase):
    def test_prompt_starts_with_goal_then_rules(self) -> None:
        prompt = load_money_guide_prompt()
        self.assertTrue(prompt.startswith("# Goal"))
        self.assertIn("# Key Rules", prompt)
        self.assertNotIn("# Examples", prompt)

    def test_stub_reads_october_summary(self) -> None:
        decoy = Decoy()
        ledger_api = decoy.mock(cls=LedgerApi)
        decoy.when(ledger_api.month_summary(month="2026-10")).then_return(
            {
                "month": "2026-10",
                "income_cents": 850000,
                "spend_cents": 4599,
                "unsettled": {
                    "pending_count": 1,
                    "uncategorized_count": 1,
                    "unknown_purpose_count": 5,
                },
            }
        )
        agent = StubMoneyGuide(ledger_tools=LedgerTools(ledger_api=ledger_api))
        reply = agent.run_turn(user_text="What is my October summary?")
        self.assertIn("$8500.00", reply)
        self.assertIn("$45.99", reply)
        self.assertIsInstance(agent, AgentRunner)

    def test_stub_recategorize_calls_the_ledger_tool(self) -> None:
        decoy = Decoy()
        ledger_api = decoy.mock(cls=LedgerApi)
        decoy.when(
            ledger_api.recategorize(transaction_id="txn_000004", category="travel")
        ).then_return(
            {
                "id": "txn_000004",
                "merchant": "Delta Air Lines",
                "category": "travel",
            }
        )
        agent = StubMoneyGuide(ledger_tools=LedgerTools(ledger_api=ledger_api))
        reply = agent.run_turn(
            user_text="Recategorize txn_000004 as travel",
        )
        self.assertIn("Delta Air Lines", reply)
        decoy.verify(
            ledger_api.recategorize(transaction_id="txn_000004", category="travel"),
            times=1,
        )

    def test_live_agent_runs_a_tool_then_answers(self) -> None:
        decoy = Decoy()
        ledger_api = decoy.mock(cls=LedgerApi)
        openai_chat = decoy.mock(cls=OpenAiChat)
        decoy.when(ledger_api.month_summary(month="2026-10")).then_return(
            {"month": "2026-10", "income_cents": 850000, "spend_cents": 4599}
        )
        tools = LedgerTools(ledger_api=ledger_api)
        decoy.when(
            openai_chat.complete(
                messages=[
                    {"role": "system", "content": "prompt"},
                    {"role": "user", "content": "summary"},
                ],
                tools=tools.openai_tools(),
            )
        ).then_return(
            {
                "role": "assistant",
                "tool_calls": [
                    {
                        "id": "call_1",
                        "function": {
                            "name": "month_summary",
                            "arguments": '{"month": "2026-10"}',
                        },
                    }
                ],
            }
        )
        decoy.when(
            openai_chat.complete(
                messages=[
                    {"role": "system", "content": "prompt"},
                    {"role": "user", "content": "summary"},
                    {
                        "role": "assistant",
                        "tool_calls": [
                            {
                                "id": "call_1",
                                "function": {
                                    "name": "month_summary",
                                    "arguments": '{"month": "2026-10"}',
                                },
                            }
                        ],
                    },
                    {
                        "role": "tool",
                        "tool_call_id": "call_1",
                        "content": '{"month": "2026-10", "income_cents": 850000, "spend_cents": 4599}',
                    },
                ],
                tools=tools.openai_tools(),
            )
        ).then_return({"role": "assistant", "content": "Income is $8500.00."})
        agent = MoneyGuideAgent(
            ledger_tools=tools,
            openai_chat=openai_chat,
            prompt="prompt",
        )
        self.assertEqual(agent.run_turn(user_text="summary"), "Income is $8500.00.")

    def test_provide_uses_stub_without_openai(self) -> None:
        decoy = Decoy()
        ledger_api = decoy.mock(cls=LedgerApi)
        agent = provide_money_guide(
            ledger_tools=LedgerTools(ledger_api=ledger_api),
            openai_chat=None,
        )
        self.assertIsInstance(agent, StubMoneyGuide)


if __name__ == "__main__":
    unittest.main()
