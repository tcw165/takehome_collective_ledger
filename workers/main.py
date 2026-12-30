"""Temporal worker process. Chat turns run from the agent_run task queue."""

import asyncio
import os
import signal
from datetime import timedelta

from temporalio.worker import Worker

from workers.activities.turn_activities import TurnActivities
from workers.di.container import WorkerContainer, prepare_app
from workers.workflow.contract.contract import TASK_QUEUE
from workers.workflow.workflow import AgentWorkflow


def temporal_endpoint(
    *,
    host: str | None = None,
    port: int | None = None,
) -> tuple[str, int]:
    """Host and port from TEMPORAL_ADDRESS, then localhost:7233."""
    current = os.environ.get("TEMPORAL_ADDRESS", "")
    current_host, separator, current_port = current.partition(":")
    resolved_host = host or current_host or "localhost"
    if port is not None:
        resolved_port = port
    elif separator and current_port:
        resolved_port = int(current_port)
    else:
        resolved_port = 7233
    return resolved_host, resolved_port


async def run_worker(
    *,
    container: WorkerContainer,
    shutdown: asyncio.Event,
) -> None:
    """Poll the agent task queue until the process stops."""
    activities = TurnActivities(chat_manager=container.chat_manager())
    temporal_client = await container.temporal_client().get()
    task_queue = os.environ.get("TEMPORAL_AGENT_QUEUE", TASK_QUEUE)
    worker = Worker(
        temporal_client,
        task_queue=task_queue,
        workflows=[AgentWorkflow],
        activities=[activities.run_job],
        graceful_shutdown_timeout=timedelta(seconds=30),
    )
    async with worker:
        await shutdown.wait()


def main() -> None:
    """Connect to Temporal and poll until SIGTERM."""
    container = prepare_app()
    loop = asyncio.new_event_loop()
    shutdown = asyncio.Event()
    for signum in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(signum, shutdown.set)
    try:
        loop.run_until_complete(run_worker(container=container, shutdown=shutdown))
    except KeyboardInterrupt:
        shutdown.set()
        loop.run_until_complete(loop.shutdown_asyncgens())
    finally:
        for signum in (signal.SIGINT, signal.SIGTERM):
            loop.remove_signal_handler(signum)
        loop.close()
