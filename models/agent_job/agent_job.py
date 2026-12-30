"""One agent run for a conversation. Stored in the agent_job table."""

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict


class AgentJobStatus(str, Enum):
    """Queued, running, or a terminal result."""

    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"
    timeout = "timeout"

    def is_ended(self) -> bool:
        """True when the job will not change again."""
        return self in {
            AgentJobStatus.completed,
            AgentJobStatus.failed,
            AgentJobStatus.cancelled,
            AgentJobStatus.timeout,
        }


class AgentJob(BaseModel):
    """One run of one conversation."""

    model_config = ConfigDict(frozen=True)

    job_id: str
    conversation_id: str
    user_id: str
    status: AgentJobStatus
    from_message: str
    from_message_at: datetime
    ttl: int

    def to_dynamodb(self) -> dict[str, Any]:
        """Job row keyed by ``job_id``."""
        return {
            "job_id": self.job_id,
            "conversation_id": self.conversation_id,
            "user_id": self.user_id,
            "status": self.status.value,
            "from_message": self.from_message,
            "from_message_at": self.from_message_at.isoformat(),
            "ttl": self.ttl,
        }

    @classmethod
    def from_dynamodb(cls, item: dict[str, Any]) -> "AgentJob":
        """Parse a job row."""
        return cls(
            job_id=str(item["job_id"]),
            conversation_id=str(item["conversation_id"]),
            user_id=str(item["user_id"]),
            status=AgentJobStatus(str(item["status"])),
            from_message=str(item["from_message"]),
            from_message_at=datetime.fromisoformat(str(item["from_message_at"])),
            ttl=int(item["ttl"]),
        )
