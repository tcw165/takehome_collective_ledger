"""Activity that pages Ledgerly into Postgres."""

import asyncio

from temporalio import activity

from workers.ledgerly_sync_workers.di.container import LedgerlySyncWorkerContainer
from workers.ledgerly_sync_workers.run_once import run_once


class LedgerlySyncActivities:
    """Runs one Ledgerly sync. The schedule workflow calls this."""

    def __init__(self, *, container: LedgerlySyncWorkerContainer) -> None:
        self._container = container

    @activity.defn
    async def sync(self) -> None:
        """Sync the seeded user through the worker container."""
        await asyncio.to_thread(run_once, container=self._container)
