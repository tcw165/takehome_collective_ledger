"""Activities the chat worker polls."""

import asyncio

from temporalio import activity

from agents_platform.chat_manager.protocol import ChatManager


class TurnActivities:
    """Runs one chat job. The workflow schedules this method."""

    def __init__(self, *, chat_manager: ChatManager) -> None:
        self._chat_manager = chat_manager

    @activity.defn
    async def run_job(self, job_id: str) -> None:
        """Load the job and run the agent turn."""
        await asyncio.to_thread(self._chat_manager.run_job, job_id=job_id)
