"""Agent job store protocol."""

from typing import Protocol, runtime_checkable

from models.agent_job.agent_job import AgentJob
from models.agent_job_pointer.agent_job_pointer import AgentJobPointer


@runtime_checkable
class AgentJobStore(Protocol):
    """Reads and writes agent jobs and conversation pointers."""

    def put_job(self, agent_job: AgentJob) -> None:
        """Write the job row. A later write with the same id replaces it."""
        ...

    def get_job(self, *, job_id: str) -> AgentJob | None:
        """Read a job by id. None when that id is absent."""
        ...

    def put_pointer(self, pointer: AgentJobPointer) -> None:
        """Write the current-job pointer for a conversation."""
        ...

    def get_job_by_conversation(self, *, conversation_id: str) -> AgentJob | None:
        """Load the pointer, then the job it names. None when either is absent."""
        ...

    def list_queued_jobs(self) -> list[AgentJob]:
        """Jobs waiting for a worker. Pointer rows are omitted."""
        ...
