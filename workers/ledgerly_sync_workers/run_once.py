"""One Ledgerly sync pass used by the Temporal activity."""

from workers.ledgerly_sync_workers.di.container import LedgerlySyncWorkerContainer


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
