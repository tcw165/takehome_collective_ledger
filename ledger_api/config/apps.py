from django.apps import AppConfig


class LedgerConfig(AppConfig):
    """Bind the process container when Django starts."""

    name = "ledger_api.config"
    label = "ledger"
    verbose_name = "Ledger"

    def ready(self) -> None:
        from ledger_api.di.container import prepare_app
        from ledger_api.di.deps import bind_app_container

        bind_app_container(container=prepare_app())
