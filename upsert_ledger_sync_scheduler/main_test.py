import asyncio
import unittest

from decoy import Decoy

from agents_platform.clients.ledger_sync_schedule.protocol import LedgerSyncSchedule
from upsert_ledger_sync_scheduler.di.container import UpsertContainer, prepare_app
from upsert_ledger_sync_scheduler.main import upsert_once


class _FakeSchedule(LedgerSyncSchedule):
    def __init__(self) -> None:
        self.calls = 0

    async def upsert(self) -> None:
        self.calls += 1


class UpsertMainTest(unittest.TestCase):
    def test_upsert_container_does_not_need_other_processes(self) -> None:
        container = UpsertContainer()
        self.assertIsNotNone(container)

    def test_prepare_app_builds_upsert_container(self) -> None:
        container = prepare_app()
        self.assertIs(container.temporal_client(), container.temporal_client())
        self.assertIs(
            container.ledger_sync_schedule(),
            container.ledger_sync_schedule(),
        )

    def test_upsert_once_writes_the_schedule(self) -> None:
        schedule = _FakeSchedule()
        container = UpsertContainer()
        container.ledger_sync_schedule.override(schedule)
        asyncio.run(upsert_once(container=container))
        self.assertEqual(schedule.calls, 1)

    def test_decoy_schedule_matches_protocol(self) -> None:
        decoy = Decoy()
        schedule = decoy.mock(cls=LedgerSyncSchedule)
        self.assertIsInstance(schedule, LedgerSyncSchedule)


if __name__ == "__main__":
    unittest.main()
