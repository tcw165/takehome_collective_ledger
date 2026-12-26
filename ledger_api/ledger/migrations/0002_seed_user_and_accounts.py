from datetime import datetime, timezone

from django.db import migrations


def seed_user_and_accounts(apps, schema_editor) -> None:
    del schema_editor
    user_row = apps.get_model("ledger_data", "LedgerUserRow")
    account_row = apps.get_model("ledger_data", "LedgerAccountRow")
    user_row.objects.update_or_create(
        user_id="user_seed",
        defaults={
            "display_name": "Seed user",
            "created_at": datetime(2026, 10, 1, tzinfo=timezone.utc),
        },
    )
    account_row.objects.update_or_create(
        account_id="acc_checking",
        defaults={"user_id": "user_seed", "kind": "checking"},
    )
    account_row.objects.update_or_create(
        account_id="acc_card",
        defaults={"user_id": "user_seed", "kind": "card"},
    )


def unseed_user_and_accounts(apps, schema_editor) -> None:
    del schema_editor
    user_row = apps.get_model("ledger_data", "LedgerUserRow")
    account_row = apps.get_model("ledger_data", "LedgerAccountRow")
    account_row.objects.filter(account_id__in=["acc_checking", "acc_card"]).delete()
    user_row.objects.filter(user_id="user_seed").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("ledger_data", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_user_and_accounts, unseed_user_and_accounts),
    ]
