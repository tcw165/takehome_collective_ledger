"""Ledgerly sync worker. Pages Ledgerly into Postgres."""

import os
import time

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "workers.ledgerly_sync_workers.settings.django_settings",
)

import django

django.setup()

from workers.ledgerly_sync_workers.di.container import (
    LedgerlySyncWorkerContainer,
    prepare_app,
)

_LOOP_SLEEP_SECONDS = 30


def run_once(*, container: LedgerlySyncWorkerContainer) -> int:
    """Ping Postgres, sync the seeded user, then link detected money fields."""
    container.ledger_db().ping()
    user = container.user_store().get_seeded_user()
    synced_count = container.ledgerly_sync().sync_user(user_id=user.user_id)
    container.money_query().link_detected_fields(user_id=user.user_id)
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
