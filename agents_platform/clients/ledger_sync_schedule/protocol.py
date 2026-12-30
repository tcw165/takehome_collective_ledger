"""Ledgerly sync schedule protocol. Implementations live in child modules."""

from typing import Protocol, runtime_checkable


@runtime_checkable
class LedgerSyncSchedule(Protocol):
    """Writes the desired Ledgerly sync Schedule into Temporal."""

    async def upsert(self) -> None:
        """Create the Schedule, or update it when the spec in code changed."""
        ...
