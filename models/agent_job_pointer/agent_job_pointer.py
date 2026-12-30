"""Pointer from a conversation to its current agent job."""

from typing import Any

from pydantic import BaseModel, ConfigDict


class AgentJobPointer(BaseModel):
    """Current job for one conversation, stored in the agent_job table."""

    model_config = ConfigDict(frozen=True)

    conversation_id: str
    target_job_id: str
    ttl: int

    @classmethod
    def key_for(cls, conversation_id: str) -> str:
        """Hash key for the pointer row of this conversation."""
        return f"ptr#{conversation_id}"

    def to_dynamodb(self) -> dict[str, Any]:
        """Pointer row keyed by ``ptr#{conversation_id}``."""
        return {
            "job_id": self.key_for(self.conversation_id),
            "target_job_id": self.target_job_id,
            "ttl": self.ttl,
        }

    @classmethod
    def from_dynamodb(cls, item: dict[str, Any]) -> "AgentJobPointer":
        """Parse a pointer row."""
        job_id = str(item["job_id"])
        prefix = "ptr#"
        if not job_id.startswith(prefix):
            raise ValueError("pointer job_id must start with ptr#")
        return cls(
            conversation_id=job_id[len(prefix) :],
            target_job_id=str(item["target_job_id"]),
            ttl=int(item["ttl"]),
        )
