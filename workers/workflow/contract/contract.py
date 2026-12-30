"""Task queue name shared by the chat worker and scheduler."""

from typing import Final, Literal

TASK_QUEUE: Final[Literal["agent_run"]] = "agent_run"
WORKFLOW_NAME: Final[Literal["AgentWorkflow"]] = "AgentWorkflow"
