"""Ledgerly sync worker. Pages Ledgerly into Postgres."""

import time

from workers.ledgerly_sync_workers.di.container import (
    LedgerlySyncWorkerContainer,
    prepare_app,
)

_LOOP_SLEEP_SECONDS = 30


def run_once(*, container: LedgerlySyncWorkerContainer) -> int:
    """Ping Postgres, sync the seeded user, then link detected money fields."""
    ledger_db = container.ledger_db()
    ledger_db.ping()

    user_store = container.user_store()
    ledgerly_sync = container.ledgerly_sync()
    money_query = container.money_query()

    user = user_store.get_seeded_user()
    synced_count = ledgerly_sync.sync_user(user_id=user.user_id)

    money_query.link_detected_fields(user_id=user.user_id)

    return synced_count


def main() -> None:
    """Keep the worker alive and refresh the ledger cache."""
    container = prepare_app()
    while True:
        try:
            synced_count = run_once(container=container)
            print(f"synced {synced_count} transactions", flush=True)
        except Exception as error:
            print(f"ledgerly sync worker error: {error}", flush=True)
        time.sleep(_LOOP_SLEEP_SECONDS)
