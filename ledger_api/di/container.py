"""Process composition root for the Django API."""

import os

from dependency_injector import containers, providers

from ledger_api.clients.ledger_db.django.django_ledger_db import provide_django_ledger_db
from ledger_api.clients.ledgerly.http.http_ledgerly import provide_http_ledgerly
from ledger_api.stores.account_store.django.django_account_store import provide_django_account_store
from ledger_api.stores.transaction_store.django.django_transaction_store import (
    provide_django_transaction_store,
)
from ledger_api.money.money_query.store.store_money_query import provide_store_money_query
from ledger_api.stores.user_store.django.django_user_store import provide_django_user_store
from ledger_api.sync.ledgerly_sync.http.http_ledgerly_sync import provide_http_ledgerly_sync


class AppContainer(containers.DeclarativeContainer):
    """Holds the API process singletons."""

    config = providers.Configuration()

    ledgerly_client = providers.Singleton(
        provide_http_ledgerly,
        vendor_url=config.vendor_url,
    )
    ledger_db = providers.Singleton(provide_django_ledger_db)
    transaction_store = providers.Singleton(
        provide_django_transaction_store,
        ledger_db=ledger_db,
    )
    account_store = providers.Singleton(
        provide_django_account_store,
        ledger_db=ledger_db,
    )
    user_store = providers.Singleton(
        provide_django_user_store,
        ledger_db=ledger_db,
    )
    ledgerly_sync = providers.Singleton(
        provide_http_ledgerly_sync,
        ledgerly_client=ledgerly_client,
        transaction_store=transaction_store,
    )
    money_query = providers.Singleton(
        provide_store_money_query,
        transaction_store=transaction_store,
        account_store=account_store,
    )


def prepare_app() -> AppContainer:
    """Build the process container from the environment."""
    container = AppContainer()
    container.config.vendor_url.from_value(
        os.environ.get("VENDOR_URL", "http://vendor:8080")
    )
    container.check_dependencies()
    return container
