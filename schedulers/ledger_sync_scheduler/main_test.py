import asyncio
import unittest

from decoy import Decoy

from agents_platform.clients.ledger_sync_schedule.protocol import LedgerSyncSchedule
from schedulers.ledger_sync_scheduler.di.container import LedgerSyncSchedulerContainer, prepare_app
from schedulers.ledger_sync_scheduler.main import upsert_once


class _FakeSchedule(LedgerSyncSchedule):
    def __init__(self) -> None:
        self.calls = 0

    async def upsert(self) -> None:
        self.calls += 1


class LedgerSyncSchedulerMainTest(unittest.TestCase):
    def test_scheduler_container_does_not_need_other_processes(self) -> None:
        container = LedgerSyncSchedulerContainer()
        self.assertIsNotNone(container)

    def test_prepare_app_builds_scheduler_container(self) -> None:
        container = prepare_app()
        first_temporal_client = container.temporal_client()
        second_temporal_client = container.temporal_client()
        first_ledger_sync_schedule = container.ledger_sync_schedule()
        second_ledger_sync_schedule = container.ledger_sync_schedule()
        self.assertIs(first_temporal_client, second_temporal_client)
        self.assertIs(first_ledger_sync_schedule, second_ledger_sync_schedule)

    def test_upsert_once_writes_the_schedule(self) -> None:
        schedule = _FakeSchedule()
        container = LedgerSyncSchedulerContainer()
        container.ledger_sync_schedule.override(schedule)
        asyncio.run(upsert_once(container=container))
        self.assertEqual(schedule.calls, 1)

    def test_decoy_schedule_matches_protocol(self) -> None:
        decoy = Decoy()
        schedule = decoy.mock(cls=LedgerSyncSchedule)
        self.assertIsInstance(schedule, LedgerSyncSchedule)


if __name__ == "__main__":
    unittest.main()
