import unittest

from decoy import Decoy

from agents_platform.clients.dynamo_db.protocol import DynamoDb
from workers.money_guide_workers.di.container import WorkerContainer, prepare_app
from workers.money_guide_workers.main import temporal_endpoint


class WorkerMainTest(unittest.TestCase):
    def test_worker_container_does_not_need_agent_api(self) -> None:
        decoy = Decoy()
        dynamo_db = decoy.mock(cls=DynamoDb)
        decoy.when(dynamo_db.ping()).then_return(None)
        container = WorkerContainer()
        container.dynamo_db.override(dynamo_db)
        dynamo_db = container.dynamo_db()
        dynamo_db.ping()
        decoy.verify(dynamo_db.ping(), times=1)

    def test_prepare_app_builds_worker_container(self) -> None:
        container = prepare_app()
        first_db = container.dynamo_db()
        second_db = container.dynamo_db()
        self.assertIs(first_db, second_db)
        first_chat_manager = container.chat_manager()
        second_chat_manager = container.chat_manager()
        self.assertIs(first_chat_manager, second_chat_manager)
        first_temporal_client = container.temporal_client()
        second_temporal_client = container.temporal_client()
        self.assertIs(first_temporal_client, second_temporal_client)

    def test_temporal_endpoint_reads_temporal_address(self) -> None:
        host, port = temporal_endpoint()
        self.assertEqual(host, "localhost")
        self.assertEqual(port, 7233)


if __name__ == "__main__":
    unittest.main()
