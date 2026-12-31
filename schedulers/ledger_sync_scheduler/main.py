"""One-shot process that writes the Ledgerly sync Schedule, then exits."""

import asyncio

from schedulers.ledger_sync_scheduler.di.container import LedgerSyncSchedulerContainer, prepare_app

_ATTEMPTS = 20
_DELAY_SECONDS = 1


async def upsert_once(*, container: LedgerSyncSchedulerContainer) -> None:
    """Write the desired Schedule. Retry while Temporal is still coming up."""
    last_error: Exception | None = None
    ledger_sync_schedule = container.ledger_sync_schedule()
    for _ in range(_ATTEMPTS):
        try:
            await ledger_sync_schedule.upsert()
            return
        except Exception as error:
            last_error = error
            await asyncio.sleep(_DELAY_SECONDS)
    if last_error is not None:
        raise last_error


def main() -> None:
    """Create or update the ledgerly-sync Schedule, then exit."""
    container = prepare_app()
    asyncio.run(upsert_once(container=container))
