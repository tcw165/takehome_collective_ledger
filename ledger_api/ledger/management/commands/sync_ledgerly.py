"""Sync Ledgerly pages into the ledger database."""

from django.core.management.base import BaseCommand

from ledger_api.di.deps import get_app_container


class Command(BaseCommand):
    """Page through Ledgerly and upsert each row for the seeded user."""

    help = "Sync Ledgerly transactions into the ledger database."

    def handle(self, *args: object, **options: object) -> None:
        del args, options
        container = get_app_container()
        user = container.user_store().get_seeded_user()
        synced_count = container.ledgerly_sync().sync_user(user_id=user.user_id)
        self.stdout.write(f"synced {synced_count} transactions")
