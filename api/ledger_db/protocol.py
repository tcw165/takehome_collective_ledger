"""App database protocol.

Postgres stays the store. This module is the parent interface. Implementations
live in child modules and depend on this protocol.
"""

from typing import Protocol, runtime_checkable


@runtime_checkable
class LedgerDb(Protocol):
    """App database handle used by the API process."""

    def ping(self) -> None:
        """Raise if the database cannot answer a trivial query."""
        ...
