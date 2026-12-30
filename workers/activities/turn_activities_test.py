import asyncio
import unittest

from decoy import Decoy

from agents_platform.chat_manager.protocol import ChatManager
from workers.activities.turn_activities import TurnActivities


class TurnActivitiesTest(unittest.TestCase):
    def test_run_job_calls_the_chat_manager(self) -> None:
        decoy = Decoy()
        chat_manager = decoy.mock(cls=ChatManager)
        decoy.when(chat_manager.run_job(job_id="job_1")).then_return(None)
        activities = TurnActivities(chat_manager=chat_manager)
        asyncio.run(activities.run_job("job_1"))
        decoy.verify(chat_manager.run_job(job_id="job_1"), times=1)


if __name__ == "__main__":
    unittest.main()
