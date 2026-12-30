import unittest

from decoy import Decoy

from agents_platform.clients.ledger_sync_schedule.protocol import LedgerSyncSchedule


class LedgerSyncScheduleProtocolTest(unittest.TestCase):
    def test_decoy_matches_protocol(self) -> None:
        decoy = Decoy()
        schedule = decoy.mock(cls=LedgerSyncSchedule)
        self.assertIsInstance(schedule, LedgerSyncSchedule)


if __name__ == "__main__":
    unittest.main()
