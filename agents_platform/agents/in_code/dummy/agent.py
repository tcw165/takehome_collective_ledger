"""Placeholder agent until the money guide is wired."""

from typing import override

from agents_platform.agent_runner.protocol import AgentRunner


class DummyAgent(AgentRunner):
    """A fixed reply that does not call a model."""

    @override
    def run_turn(self, *, user_text: str) -> str:
        del user_text
        return "The money guide is not wired yet."


def provide_dummy_agent() -> AgentRunner:
    """The placeholder runner."""
    return DummyAgent()
