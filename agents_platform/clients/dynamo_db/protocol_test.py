import unittest

from decoy import Decoy

from agents_platform.clients.dynamo_db.protocol import DynamoDb


class DynamoDbProtocolTest(unittest.TestCase):
    def test_decoy_matches_protocol(self) -> None:
        decoy = Decoy()
        client = decoy.mock(cls=DynamoDb)
        decoy.when(client.ping()).then_return(None)
        client.ping()
        self.assertIsInstance(client, DynamoDb)


if __name__ == "__main__":
    unittest.main()
