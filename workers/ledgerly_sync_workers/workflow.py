"""Workflow a Ledgerly sync Schedule tick starts."""

from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from workers.ledgerly_sync_workers.activities import LedgerlySyncActivities


@workflow.defn
class LedgerlySyncWorkflow:
    """Runs one Ledgerly sync. The activity is not retried."""

    @workflow.run
    async def run(self) -> None:
        handle = workflow.start_activity(
            LedgerlySyncActivities.sync,
            start_to_close_timeout=timedelta(minutes=5),
            retry_policy=RetryPolicy(maximum_attempts=1),
        )
        await handle
