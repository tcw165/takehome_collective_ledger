import asyncio
import unittest

from decoy import Decoy

from agents_platform.clients.ledger_api.protocol import LedgerApi
from workers.ledger_sync.activities import LedgerlySyncActivities


class LedgerlySyncActivitiesTest(unittest.TestCase):
    def test_sync_calls_the_ledger_api(self) -> None:
        decoy = Decoy()
        ledger_api = decoy.mock(cls=LedgerApi)
        decoy.when(ledger_api.sync()).then_return(
            {"user_id": "user_seed", "synced_count": 5}
        )
        activities = LedgerlySyncActivities(ledger_api=ledger_api)
        asyncio.run(activities.sync())
        decoy.verify(ledger_api.sync(), times=1)


if __name__ == "__main__":
    unittest.main()
