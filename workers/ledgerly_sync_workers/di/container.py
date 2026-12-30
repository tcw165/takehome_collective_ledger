"""Process composition root for the Ledgerly sync worker.

This container must not import ``ledger_api.di.container``,
``agent_api.di.container``, or ``workers.money_guide_workers.di.container``.
"""

import os

from dependency_injector import containers, providers

from agents_platform.clients.temporal.sdk.sdk_temporal_client import (
    provide_sdk_temporal_client,
)
from ledger_api.clients.ledger_db.psycopg.psycopg_ledger_db import (
    provide_psycopg_connection,
    provide_psycopg_ledger_db,
)
from ledger_api.clients.ledgerly.http.http_ledgerly import provide_http_ledgerly
from ledger_api.money.money_query.store.store_money_query import provide_store_money_query
from ledger_api.stores.account_store.psycopg.psycopg_account_store import (
    provide_psycopg_account_store,
)
from ledger_api.stores.transaction_store.psycopg.psycopg_transaction_store import (
    provide_psycopg_transaction_store,
)
from ledger_api.stores.user_store.psycopg.psycopg_user_store import (
    provide_psycopg_user_store,
)
from workers.ledgerly_sync_workers.ledgerly_sync.http.http_ledgerly_sync import (
    provide_http_ledgerly_sync,
)


class LedgerlySyncWorkerContainer(containers.DeclarativeContainer):
    """Holds the Ledgerly sync worker singletons."""

    config = providers.Configuration()

    ledgerly_client = providers.Singleton(
        provide_http_ledgerly,
        vendor_url=config.vendor_url,
    )
    ledger_connection = providers.Singleton(provide_psycopg_connection)
    ledger_db = providers.Singleton(
        provide_psycopg_ledger_db,
        db_connection=ledger_connection,
    )
    transaction_store = providers.Singleton(
        provide_psycopg_transaction_store,
        db_connection=ledger_connection,
    )
    account_store = providers.Singleton(
        provide_psycopg_account_store,
        db_connection=ledger_connection,
    )
    user_store = providers.Singleton(
        provide_psycopg_user_store,
        db_connection=ledger_connection,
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
    temporal_client = providers.Singleton(
        provide_sdk_temporal_client,
        address=config.temporal_address,
        namespace=config.temporal_namespace,
        api_key=config.temporal_api_key,
    )


def prepare_app() -> LedgerlySyncWorkerContainer:
    """Build the worker container from the environment."""
    container = LedgerlySyncWorkerContainer()
    container.config.vendor_url.from_value(
        os.environ.get("VENDOR_URL", "http://vendor:8080")
    )
    container.config.temporal_address.from_value(os.environ.get("TEMPORAL_ADDRESS", ""))
    container.config.temporal_namespace.from_value(
        os.environ.get("TEMPORAL_NAMESPACE", "default")
    )
    container.config.temporal_api_key.from_value(os.environ.get("TEMPORAL_API_KEY", ""))
    container.check_dependencies()
    return container
