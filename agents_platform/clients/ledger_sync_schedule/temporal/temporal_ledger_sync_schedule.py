"""Temporal implementation of the Ledgerly sync Schedule upsert."""

from typing import override

from temporalio.client import (
    Schedule,
    ScheduleActionStartWorkflow,
    ScheduleAlreadyRunningError,
    ScheduleIntervalSpec,
    ScheduleSpec,
    ScheduleUpdate,
)

from agents_platform.clients.ledger_sync_schedule.contract.contract import (
    INTERVAL,
    SCHEDULE_ID,
    TASK_QUEUE,
    WORKFLOW_ID,
    WORKFLOW_NAME,
)
from agents_platform.clients.ledger_sync_schedule.protocol import LedgerSyncSchedule
from agents_platform.clients.temporal.protocol import TemporalClient


def desired_schedule() -> Schedule:
    """The Schedule spec this process writes on every Compose boot."""
    return Schedule(
        action=ScheduleActionStartWorkflow(
            WORKFLOW_NAME,
            id=WORKFLOW_ID,
            task_queue=TASK_QUEUE,
        ),
        spec=ScheduleSpec(
            intervals=[ScheduleIntervalSpec(every=INTERVAL)],
        ),
    )


class TemporalLedgerSyncSchedule(LedgerSyncSchedule):
    """Creates or updates the ledgerly-sync Schedule. Temporal stores it."""

    def __init__(self, *, client: TemporalClient) -> None:
        self._client = client

    @override
    async def upsert(self) -> None:
        sdk_client = await self._client.get()
        schedule = desired_schedule()
        try:
            await sdk_client.create_schedule(SCHEDULE_ID, schedule)
        except ScheduleAlreadyRunningError:
            handle = sdk_client.get_schedule_handle(SCHEDULE_ID)

            def _replace(_input: object) -> ScheduleUpdate:
                return ScheduleUpdate(schedule=schedule)

            await handle.update(_replace)


def provide_temporal_ledger_sync_schedule(
    *,
    client: TemporalClient,
) -> LedgerSyncSchedule:
    """A Temporal Schedule writer for Ledgerly sync."""
    return TemporalLedgerSyncSchedule(client=client)
