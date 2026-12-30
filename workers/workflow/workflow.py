"""One chat turn workflow."""

from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from workers.activities.turn_activities import TurnActivities


@workflow.defn
class AgentWorkflow:
    """Runs one queued chat turn. The activity is not retried."""

    @workflow.run
    async def run(self, conversation_id: str, user_id: str) -> None:
        del conversation_id, user_id
        handle = workflow.start_activity(
            TurnActivities.run_job,
            workflow.info().workflow_id,
            start_to_close_timeout=timedelta(minutes=11),
            retry_policy=RetryPolicy(maximum_attempts=1),
        )
        await handle
