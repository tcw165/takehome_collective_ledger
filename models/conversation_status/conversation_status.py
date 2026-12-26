"""Conversation lifecycle. Stored as a closed enum."""

from enum import Enum


class ConversationStatus(str, Enum):
    """Open, in progress, or closed."""

    open = "OPEN"
    in_progress = "IN_PROGRESS"
    closed = "CLOSED"


def parse_conversation_status(value: str) -> ConversationStatus:
    """Parse a stored conversation status."""
    return ConversationStatus(value)
