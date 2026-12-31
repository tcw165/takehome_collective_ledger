import asyncio
import unittest
from datetime import timedelta
from typing import cast

from temporalio.client import Client, ScheduleAlreadyRunningError

from agents_platform.clients.ledger_sync_schedule.contract.contract import (
    INTERVAL,
    SCHEDULE_ID,
)
from agents_platform.clients.ledger_sync_schedule.temporal.temporal_ledger_sync_schedule import (
    TemporalLedgerSyncSchedule,
    desired_schedule,
)
from agents_platform.clients.temporal.protocol import TemporalClient


class _RecordingHandle:
    def __init__(self) -> None:
        self.updated = 0

    async def update(self, updater: object) -> None:
        del updater
        self.updated += 1


class _RecordingSdkClient:
    def __init__(self, *, already_running: bool) -> None:
        self.already_running = already_running
        self.created: list[str] = []
        self.handle = _RecordingHandle()

    async def create_schedule(self, schedule_id: str, schedule: object) -> None:
        del schedule
        if self.already_running:
            raise ScheduleAlreadyRunningError()
        self.created.append(schedule_id)

    def get_schedule_handle(self, schedule_id: str) -> _RecordingHandle:
        if schedule_id != SCHEDULE_ID:
            raise AssertionError(schedule_id)
        return self.handle


class _FakeTemporalClient(TemporalClient):
    def __init__(self, sdk_client: _RecordingSdkClient) -> None:
        self._sdk_client = sdk_client

    async def get(self) -> Client:
        return cast(Client, self._sdk_client)


class TemporalLedgerSyncScheduleTest(unittest.TestCase):
    def test_upsert_creates_the_stable_schedule_id(self) -> None:
        sdk_client = _RecordingSdkClient(already_running=False)
        writer = TemporalLedgerSyncSchedule(client=_FakeTemporalClient(sdk_client))
        asyncio.run(writer.upsert())
        self.assertEqual(sdk_client.created, [SCHEDULE_ID])
        self.assertEqual(sdk_client.handle.updated, 0)

    def test_upsert_updates_when_the_schedule_already_exists(self) -> None:
        sdk_client = _RecordingSdkClient(already_running=True)
        writer = TemporalLedgerSyncSchedule(client=_FakeTemporalClient(sdk_client))
        asyncio.run(writer.upsert())
        self.assertEqual(sdk_client.created, [])
        self.assertEqual(sdk_client.handle.updated, 1)

    def test_desired_schedule_starts_the_sync_workflow(self) -> None:
        schedule = desired_schedule()
        self.assertEqual(schedule.action.workflow, "LedgerlySyncWorkflow")
        self.assertEqual(schedule.action.task_queue, "ledgerly_sync")
        self.assertEqual(INTERVAL, timedelta(seconds=30))
        self.assertEqual(schedule.spec.intervals[0].every, INTERVAL)


if __name__ == "__main__":
    unittest.main()
