"""Temporal implementation of the agent job scheduler."""

from datetime import timedelta
from typing import override

from temporalio.common import WorkflowIDConflictPolicy, WorkflowIDReusePolicy
from temporalio.service import RPCError, RPCStatusCode

from agents_platform.clients.agent_job_scheduler.protocol import AgentJobScheduler
from agents_platform.clients.temporal.protocol import TemporalClient

_TASK_QUEUE = "agent_run"
_WORKFLOW_NAME = "AgentWorkflow"


class TemporalAgentJobScheduler(AgentJobScheduler):
    """Starts or signals the agent workflow. The caller writes the job row."""

    def __init__(
        self,
        *,
        client: TemporalClient,
        task_queue: str | None = None,
    ) -> None:
        self._client = client
        self._task_queue = task_queue or _TASK_QUEUE

    @override
    async def start(
        self,
        *,
        user_id: str,
        conversation_id: str,
        execution_id: str,
    ) -> None:
        """Start the workflow for that user. A running id is terminated. A closed id starts again."""
        client = await self._client.get()
        await client.start_workflow(
            _WORKFLOW_NAME,
            args=[conversation_id, user_id],
            id=execution_id,
            task_queue=self._task_queue,
            id_reuse_policy=WorkflowIDReusePolicy.ALLOW_DUPLICATE,
            id_conflict_policy=WorkflowIDConflictPolicy.TERMINATE_EXISTING,
            execution_timeout=timedelta(minutes=12),
        )

    @override
    async def cancel(
        self,
        *,
        execution_id: str,
    ) -> None:
        """Signal cancel. A missing workflow is success. The job row is unchanged."""
        client = await self._client.get()
        handle = client.get_workflow_handle(execution_id)
        try:
            await handle.signal("cancel")
        except RPCError as error:
            if error.status != RPCStatusCode.NOT_FOUND:
                raise


def provide_temporal_agent_job_scheduler(
    *,
    client: TemporalClient,
    task_queue: str,
) -> AgentJobScheduler:
    """A Temporal scheduler for this client and task queue."""
    return TemporalAgentJobScheduler(client=client, task_queue=task_queue)
