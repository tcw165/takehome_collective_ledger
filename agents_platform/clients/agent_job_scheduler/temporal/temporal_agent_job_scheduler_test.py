import asyncio
import unittest
from typing import cast

from temporalio.client import Client

from agents_platform.clients.agent_job_scheduler.temporal.temporal_agent_job_scheduler import (
    TemporalAgentJobScheduler,
)
from agents_platform.clients.temporal.protocol import TemporalClient


class _RecordingSdkClient:
    def __init__(self) -> None:
        self.started: list[dict[str, object]] = []

    async def start_workflow(self, workflow: str, **kwargs: object) -> None:
        self.started.append({"workflow": workflow, **kwargs})


class _FakeTemporalClient(TemporalClient):
    def __init__(self, sdk_client: _RecordingSdkClient) -> None:
        self._sdk_client = sdk_client

    async def get(self) -> Client:
        return cast(Client, self._sdk_client)


class TemporalAgentJobSchedulerTest(unittest.TestCase):
    def test_start_uses_execution_id_as_workflow_id(self) -> None:
        sdk_client = _RecordingSdkClient()
        scheduler = TemporalAgentJobScheduler(
            client=_FakeTemporalClient(sdk_client),
            task_queue="agent_run",
        )
        asyncio.run(
            scheduler.start(
                user_id="user_seed",
                conversation_id="conv_1",
                execution_id="job_1",
            )
        )
        self.assertEqual(len(sdk_client.started), 1)
        started = sdk_client.started[0]
        self.assertEqual(started["workflow"], "AgentWorkflow")
        self.assertEqual(started["id"], "job_1")
        self.assertEqual(started["task_queue"], "agent_run")
        self.assertEqual(started["args"], ["conv_1", "user_seed"])


if __name__ == "__main__":
    unittest.main()
