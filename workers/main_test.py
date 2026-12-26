import unittest

from decoy import Decoy

from clients.dynamo_db.protocol import DynamoDb
from worker_di.container import WorkerContainer


class WorkerMainTest(unittest.TestCase):
    def test_worker_container_does_not_need_agent_api(self) -> None:
        decoy = Decoy()
        dynamo_db = decoy.mock(cls=DynamoDb)
        decoy.when(dynamo_db.ping()).then_return(None)
        container = WorkerContainer()
        container.dynamo_db.override(dynamo_db)
        container.dynamo_db().ping()
        decoy.verify(dynamo_db.ping(), times=1)


if __name__ == "__main__":
    unittest.main()
