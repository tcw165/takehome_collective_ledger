"""Temporal worker process. Chat turns run from the agent task queue."""

import asyncio
import os
import signal
from datetime import timedelta
from pathlib import Path

from temporalio.worker import Worker

from workers.activities.turn_activities import TurnActivities
from workers.money_guide_workers.di.container import WorkerContainer, prepare_app
from workers.workflow.contract.contract import TASK_QUEUE
from workers.workflow.workflow import AgentWorkflow

READY_PATH = Path("/tmp/worker_ready")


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
    """Poll the chat task queue until the process stops."""
    chat_manager = container.chat_manager()
    temporal_client_provider = container.temporal_client()
    activities = TurnActivities(chat_manager=chat_manager)
    temporal_client = await temporal_client_provider.get()
    task_queue = os.environ.get("TEMPORAL_AGENT_QUEUE", TASK_QUEUE)
    chat_worker = Worker(
        temporal_client,
        task_queue=task_queue,
        workflows=[AgentWorkflow],
        activities=[activities.run_job],
        graceful_shutdown_timeout=timedelta(seconds=30),
    )
    async with chat_worker:
        READY_PATH.write_text("ready", encoding="utf-8")
        try:
            await shutdown.wait()
        finally:
            READY_PATH.unlink(missing_ok=True)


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
