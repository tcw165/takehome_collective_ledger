from django.apps import AppConfig


class LedgerAppConfig(AppConfig):
    """Django app that owns the ledger tables."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "ledger_api.ledger"
    label = "ledger_data"
    verbose_name = "Ledger data"
