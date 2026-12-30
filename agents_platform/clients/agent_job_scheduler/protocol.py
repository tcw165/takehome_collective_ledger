"""Agent job scheduler protocol. Implementations live in child modules."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class AgentJobScheduler(Protocol):
    """Starts or cancels the workflow for one chat turn."""

    async def start(
        self,
        *,
        user_id: str,
        conversation_id: str,
        execution_id: str,
    ) -> None:
        """Start the workflow for that user. Workflow id is the execution id."""
        ...

    async def cancel(
        self,
        *,
        execution_id: str,
    ) -> None:
        """Cancel the workflow. A missing workflow is success."""
        ...
