"""Django table mapping for ledger users, accounts, and transactions."""

from django.db import models


class LedgerUserRow(models.Model):
    """One user of the ledger app."""

    user_id = models.CharField(max_length=64, primary_key=True)
    display_name = models.CharField(max_length=255)
    created_at = models.DateTimeField()

    class Meta:
        db_table = "ledger_user"


class LedgerAccountRow(models.Model):
    """One checking or card account."""

    account_id = models.CharField(max_length=64, primary_key=True)
    user_id = models.CharField(max_length=64, db_index=True)
    kind = models.CharField(max_length=16)

    class Meta:
        db_table = "ledger_account"


class LedgerTransactionRow(models.Model):
    """One cached Ledgerly row plus app-owned money fields."""

    transaction_id = models.CharField(max_length=64, primary_key=True)
    user_id = models.CharField(max_length=64)
    account_id = models.CharField(max_length=64)
    posted_on = models.DateField()
    amount_cents = models.IntegerField()
    direction = models.CharField(max_length=16)
    currency = models.CharField(max_length=8)
    merchant = models.CharField(max_length=255)
    category = models.CharField(max_length=32, null=True)
    description = models.TextField()
    status = models.CharField(max_length=16)
    updated_at = models.DateTimeField()
    business_purpose = models.CharField(max_length=16)
    refund_of_id = models.CharField(max_length=64, null=True)
    recurring_series_id = models.CharField(max_length=64, null=True)
    synced_at = models.DateTimeField()

    class Meta:
        db_table = "ledger_transaction"
        indexes = [
            models.Index(
                fields=["user_id", "posted_on", "transaction_id"],
                name="ledger_txn_user_posted_id",
            ),
            models.Index(
                fields=["user_id", "category", "posted_on", "transaction_id"],
                name="ledger_txn_user_cat_posted_id",
            ),
            models.Index(
                fields=["account_id", "posted_on", "transaction_id"],
                name="ledger_txn_acct_posted_id",
            ),
        ]
