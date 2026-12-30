"""Process composition root for the one-shot Ledgerly sync Schedule upsert.

This container must not import ``agent_api.di.container``,
``workers.money_guide_workers.di.container``,
``workers.ledgerly_sync_workers.di.container``, or ``ledger_api.di.container``.
"""

import os

from dependency_injector import containers, providers

from agents_platform.clients.ledger_sync_schedule.temporal.temporal_ledger_sync_schedule import (
    provide_temporal_ledger_sync_schedule,
)
from agents_platform.clients.temporal.sdk.sdk_temporal_client import provide_sdk_temporal_client


class LedgerSyncSchedulerContainer(containers.DeclarativeContainer):
    """Holds the ledger-sync-scheduler process singletons."""

    config = providers.Configuration()

    temporal_client = providers.Singleton(
        provide_sdk_temporal_client,
        address=config.temporal_address,
        namespace=config.temporal_namespace,
        api_key=config.temporal_api_key,
    )
    ledger_sync_schedule = providers.Singleton(
        provide_temporal_ledger_sync_schedule,
        client=temporal_client,
    )


def prepare_app() -> LedgerSyncSchedulerContainer:
    """Build the scheduler container from the environment."""
    container = LedgerSyncSchedulerContainer()
    container.config.temporal_address.from_value(os.environ.get("TEMPORAL_ADDRESS", ""))
    container.config.temporal_namespace.from_value(
        os.environ.get("TEMPORAL_NAMESPACE", "default")
    )
    container.config.temporal_api_key.from_value(os.environ.get("TEMPORAL_API_KEY", ""))
    container.check_dependencies()
    return container
