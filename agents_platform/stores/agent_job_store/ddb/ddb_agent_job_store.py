"""DynamoDB implementation of the agent job store."""

from typing import Any, override

from models.agent_job.agent_job import AgentJob
from models.agent_job_pointer.agent_job_pointer import AgentJobPointer
from agents_platform.stores.agent_job_store.protocol import AgentJobStore


class DdbAgentJobStore(AgentJobStore):
    """Reads and writes the ``agent_job`` table."""

    def __init__(self, *, table: Any) -> None:
        self._table = table

    @override
    def put_job(self, agent_job: AgentJob) -> None:
        self._table.put_item(Item=agent_job.to_dynamodb())

    @override
    def get_job(self, *, job_id: str) -> AgentJob | None:
        response = self._table.get_item(Key={"job_id": job_id})
        item = response.get("Item")
        if item is None or str(item["job_id"]).startswith("ptr#"):
            return None
        return AgentJob.from_dynamodb(item)

    @override
    def put_pointer(self, pointer: AgentJobPointer) -> None:
        self._table.put_item(Item=pointer.to_dynamodb())

    @override
    def get_job_by_conversation(self, *, conversation_id: str) -> AgentJob | None:
        pointer_key = AgentJobPointer.key_for(conversation_id)
        response = self._table.get_item(Key={"job_id": pointer_key})
        item = response.get("Item")
        if item is None:
            return None
        pointer = AgentJobPointer.from_dynamodb(item)
        return self.get_job(job_id=pointer.target_job_id)

    @override
    def list_queued_jobs(self) -> list[AgentJob]:
        response = self._table.scan(
            FilterExpression="#status = :queued AND NOT begins_with(job_id, :ptr)",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={":queued": "queued", ":ptr": "ptr#"},
        )
        return [AgentJob.from_dynamodb(item) for item in response.get("Items", [])]


def provide_ddb_agent_job_store(*, table: Any) -> AgentJobStore:
    """An agent job store on the DynamoDB agent_job table."""
    return DdbAgentJobStore(table=table)
