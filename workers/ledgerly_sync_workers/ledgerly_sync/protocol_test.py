import unittest

from decoy import Decoy

from workers.ledgerly_sync_workers.ledgerly_sync.protocol import LedgerlySync


class LedgerlySyncProtocolTest(unittest.TestCase):
    def test_decoy_matches_protocol(self) -> None:
        decoy = Decoy()
        sync = decoy.mock(cls=LedgerlySync)
        decoy.when(sync.sync_user(user_id="user_seed")).then_return(5)
        self.assertEqual(sync.sync_user(user_id="user_seed"), 5)


if __name__ == "__main__":
    unittest.main()
