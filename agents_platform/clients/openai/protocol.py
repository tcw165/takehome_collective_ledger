"""OpenAI chat client protocol. Implementations live in child modules."""

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class OpenAiChat(Protocol):
    """Calls a chat-completions model with optional tools."""

    def complete(
        self,
        *,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]],
    ) -> dict[str, Any]:
        """Return the first choice message from the model."""
        ...
