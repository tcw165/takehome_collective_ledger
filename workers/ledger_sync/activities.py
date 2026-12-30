"""Activity that asks the ledger API to sync Ledgerly."""

import asyncio

from temporalio import activity

from agents_platform.clients.ledger_api.protocol import LedgerApi


class LedgerlySyncActivities:
    """Runs one Ledgerly sync. The schedule workflow calls this."""

    def __init__(self, *, ledger_api: LedgerApi) -> None:
        self._ledger_api = ledger_api

    @activity.defn
    async def sync(self) -> None:
        """POST /api/sync through the ledger API client."""
        await asyncio.to_thread(self._ledger_api.sync)
