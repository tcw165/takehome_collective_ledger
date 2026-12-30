"""Temporal client protocol. Implementations live in child modules."""

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class TemporalClient(Protocol):
    """Connects to Temporal and reuses that client."""

    async def get(self) -> Any:
        """Return the connected Temporal SDK client."""
        ...
