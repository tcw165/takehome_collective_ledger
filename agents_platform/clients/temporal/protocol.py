"""Temporal client protocol. Implementations live in child modules."""

from typing import Protocol, runtime_checkable

from temporalio.client import Client


@runtime_checkable
class TemporalClient(Protocol):
    """Connects to Temporal and reuses that client."""

    async def get(self) -> Client:
        """Return the connected Temporal SDK client."""
        ...
