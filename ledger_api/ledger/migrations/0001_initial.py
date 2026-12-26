from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies: list[tuple[str, str]] = []

    operations = [
        migrations.CreateModel(
            name="LedgerUserRow",
            fields=[
                (
                    "user_id",
                    models.CharField(max_length=64, primary_key=True, serialize=False),
                ),
                ("display_name", models.CharField(max_length=255)),
                ("created_at", models.DateTimeField()),
            ],
            options={"db_table": "ledger_user"},
        ),
        migrations.CreateModel(
            name="LedgerAccountRow",
            fields=[
                (
                    "account_id",
                    models.CharField(max_length=64, primary_key=True, serialize=False),
                ),
                ("user_id", models.CharField(db_index=True, max_length=64)),
                ("kind", models.CharField(max_length=16)),
            ],
            options={"db_table": "ledger_account"},
        ),
        migrations.CreateModel(
            name="LedgerTransactionRow",
            fields=[
                (
                    "transaction_id",
                    models.CharField(max_length=64, primary_key=True, serialize=False),
                ),
                ("user_id", models.CharField(max_length=64)),
                ("account_id", models.CharField(max_length=64)),
                ("posted_on", models.DateField()),
                ("amount_cents", models.IntegerField()),
                ("direction", models.CharField(max_length=16)),
                ("currency", models.CharField(max_length=8)),
                ("merchant", models.CharField(max_length=255)),
                ("category", models.CharField(max_length=32, null=True)),
                ("description", models.TextField()),
                ("status", models.CharField(max_length=16)),
                ("updated_at", models.DateTimeField()),
                ("business_purpose", models.CharField(max_length=16)),
                ("refund_of_id", models.CharField(max_length=64, null=True)),
                ("recurring_series_id", models.CharField(max_length=64, null=True)),
                ("synced_at", models.DateTimeField()),
            ],
            options={"db_table": "ledger_transaction"},
        ),
        migrations.AddIndex(
            model_name="ledgertransactionrow",
            index=models.Index(
                fields=["user_id", "posted_on", "transaction_id"],
                name="ledger_txn_user_posted_id",
            ),
        ),
        migrations.AddIndex(
            model_name="ledgertransactionrow",
            index=models.Index(
                fields=["user_id", "category", "posted_on", "transaction_id"],
                name="ledger_txn_user_cat_posted_id",
            ),
        ),
        migrations.AddIndex(
            model_name="ledgertransactionrow",
            index=models.Index(
                fields=["account_id", "posted_on", "transaction_id"],
                name="ledger_txn_acct_posted_id",
            ),
        ),
    ]
