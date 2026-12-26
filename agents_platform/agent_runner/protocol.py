"""Agent runner protocol. Implementations live in child modules."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class AgentRunner(Protocol):
    """Runs one user turn and returns the assistant text."""

    def run_turn(self, *, user_text: str) -> str:
        """Answer one user message."""
        ...
