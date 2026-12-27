import unittest

from decoy import Decoy

from agents_platform.chat_manager.protocol import ChatManager
from agents_platform.clients.dynamo_db.protocol import DynamoDb
from workers.di.container import WorkerContainer, prepare_app
from workers.main import run_once


class WorkerMainTest(unittest.TestCase):
    def test_worker_container_does_not_need_agent_api(self) -> None:
        decoy = Decoy()
        dynamo_db = decoy.mock(cls=DynamoDb)
        decoy.when(dynamo_db.ping()).then_return(None)
        container = WorkerContainer()
        container.dynamo_db.override(dynamo_db)
        container.dynamo_db().ping()
        decoy.verify(dynamo_db.ping(), times=1)

    def test_prepare_app_builds_worker_container(self) -> None:
        container = prepare_app()
        first_db = container.dynamo_db()
        second_db = container.dynamo_db()
        self.assertIs(first_db, second_db)
        self.assertIs(container.chat_manager(), container.chat_manager())

    def test_run_once_uses_the_process_container(self) -> None:
        decoy = Decoy()
        dynamo_db = decoy.mock(cls=DynamoDb)
        chat_manager = decoy.mock(cls=ChatManager)
        decoy.when(dynamo_db.ping()).then_return(None)
        decoy.when(chat_manager.run_queued_jobs()).then_return(2)
        container = WorkerContainer()
        container.dynamo_db.override(dynamo_db)
        container.chat_manager.override(chat_manager)
        ran = run_once(container=container)
        self.assertEqual(ran, 2)
        decoy.verify(dynamo_db.ping(), times=1)
        decoy.verify(chat_manager.run_queued_jobs(), times=1)


if __name__ == "__main__":
    unittest.main()
