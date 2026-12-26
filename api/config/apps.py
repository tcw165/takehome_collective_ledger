from django.apps import AppConfig

from di.container import prepare_app
from di.deps import bind_app_container


class LedgerConfig(AppConfig):
    """Bind the process container when Django starts."""

    name = "config"
    label = "ledger"
    verbose_name = "Ledger"

    def ready(self) -> None:
        bind_app_container(container=prepare_app())
