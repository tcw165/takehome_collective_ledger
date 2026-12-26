"""DynamoDB client protocol. Implementations live in child modules."""

from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class DynamoDb(Protocol):
    """Talks to the Agent Database."""

    def ping(self) -> None:
        """Raise when DynamoDB is unreachable."""
        ...

    def table(self, table_name: str) -> Any:
        """Return a table resource for ``table_name``."""
        ...
