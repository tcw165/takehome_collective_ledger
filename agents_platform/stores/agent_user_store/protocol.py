"""Agent user store protocol. Implementations live in child modules."""

from typing import Protocol, runtime_checkable

from models.user.user import User


@runtime_checkable
class AgentUserStore(Protocol):
    """Reads and writes DynamoDB agent users."""

    def put_user(self, user: User) -> None:
        """Write the user row. A later write with the same id replaces it."""
        ...

    def get_user(self, *, user_id: str) -> User | None:
        """Read a user by id. None when that id is absent."""
        ...

    def get_seeded_user(self) -> User:
        """Return the single seeded user. Raises LookupError when missing."""
        ...
