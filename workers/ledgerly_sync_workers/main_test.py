import unittest
from datetime import datetime, timezone

from decoy import Decoy

from ledger_api.clients.ledger_db.protocol import LedgerDb
from ledger_api.money.money_query.protocol import MoneyQuery
from ledger_api.stores.user_store.protocol import UserStore
from models.ledger_user.ledger_user import LedgerUser
from workers.ledgerly_sync_workers.di.container import (
    LedgerlySyncWorkerContainer,
    prepare_app,
)
from workers.ledgerly_sync_workers.ledgerly_sync.protocol import LedgerlySync
from workers.ledgerly_sync_workers.main import run_once, temporal_endpoint


def _user() -> LedgerUser:
    return LedgerUser(
        user_id="user_seed",
        display_name="Seed user",
        created_at=datetime(2026, 10, 1, tzinfo=timezone.utc),
    )


class LedgerlySyncWorkerMainTest(unittest.TestCase):
    def test_prepare_app_builds_worker_container(self) -> None:
        container = prepare_app()
        first_ledgerly_client = container.ledgerly_client()
        second_ledgerly_client = container.ledgerly_client()
        first_temporal_client = container.temporal_client()
        second_temporal_client = container.temporal_client()
        self.assertIs(first_ledgerly_client, second_ledgerly_client)
        self.assertIs(first_temporal_client, second_temporal_client)

    def test_run_once_syncs_seeded_user(self) -> None:
        decoy = Decoy()
        ledger_db = decoy.mock(cls=LedgerDb)
        user_store = decoy.mock(cls=UserStore)
        ledgerly_sync = decoy.mock(cls=LedgerlySync)
        money_query = decoy.mock(cls=MoneyQuery)
        decoy.when(ledger_db.ping()).then_return(None)
        decoy.when(user_store.get_seeded_user()).then_return(_user())
        decoy.when(ledgerly_sync.sync_user(user_id="user_seed")).then_return(5)
        decoy.when(money_query.link_detected_fields(user_id="user_seed")).then_return(
            None
        )
        container = LedgerlySyncWorkerContainer()
        container.ledger_db.override(ledger_db)
        container.user_store.override(user_store)
        container.ledgerly_sync.override(ledgerly_sync)
        container.money_query.override(money_query)
        synced_count = run_once(container=container)
        self.assertEqual(synced_count, 5)
        decoy.verify(ledger_db.ping(), times=1)
        decoy.verify(user_store.get_seeded_user(), times=1)
        decoy.verify(ledgerly_sync.sync_user(user_id="user_seed"), times=1)
        decoy.verify(money_query.link_detected_fields(user_id="user_seed"), times=1)

    def test_temporal_endpoint_reads_temporal_address(self) -> None:
        host, port = temporal_endpoint()
        self.assertEqual(host, "localhost")
        self.assertEqual(port, 7233)


if __name__ == "__main__":
    unittest.main()
