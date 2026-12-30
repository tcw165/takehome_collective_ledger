import unittest

from decoy import Decoy

from agents_platform.clients.temporal.protocol import TemporalClient


class TemporalClientProtocolTest(unittest.TestCase):
    def test_decoy_matches_protocol(self) -> None:
        decoy = Decoy()
        client = decoy.mock(cls=TemporalClient)
        self.assertIsInstance(client, TemporalClient)


if __name__ == "__main__":
    unittest.main()
