"""Process composition root for the Django API."""

import os

from dependency_injector import containers, providers

from clients.ledger_db.django.django_ledger_db import provide_django_ledger_db
from clients.ledgerly.http.http_ledgerly import provide_http_ledgerly


class AppContainer(containers.DeclarativeContainer):
    """Holds the API process singletons."""

    config = providers.Configuration()

    ledgerly_client = providers.Singleton(
        provide_http_ledgerly,
        vendor_url=config.vendor_url,
    )
    ledger_db = providers.Singleton(provide_django_ledger_db)


def prepare_app() -> AppContainer:
    """Build the process container from the environment."""
    container = AppContainer()
    container.config.vendor_url.from_value(
        os.environ.get("VENDOR_URL", "http://vendor:8080")
    )
    container.check_dependencies()
    return container
