"""Process composition root for the agent API."""

import os

from dependency_injector import containers, providers

from agents.in_code.dummy.agent import provide_dummy_agent
from clients.dynamo_db.boto.boto_dynamo_db import provide_boto_dynamo_db
from stores.agent_job_store.ddb.ddb_agent_job_store import provide_ddb_agent_job_store
from stores.agent_user_store.ddb.ddb_agent_user_store import provide_ddb_agent_user_store
from stores.messaging_store.ddb.ddb_messaging_store import provide_ddb_messaging_store


class AppContainer(containers.DeclarativeContainer):
    """Holds the agent API process singletons."""

    config = providers.Configuration()

    dynamo_db = providers.Singleton(
        provide_boto_dynamo_db,
        endpoint_url=config.dynamodb_endpoint_url,
    )
    agent_user_store = providers.Singleton(
        provide_ddb_agent_user_store,
        table=providers.Callable(
            lambda dynamo_db: dynamo_db.table("user"),
            dynamo_db,
        ),
    )
    messaging_store = providers.Singleton(
        provide_ddb_messaging_store,
        table=providers.Callable(
            lambda dynamo_db: dynamo_db.table("conversation"),
            dynamo_db,
        ),
    )
    agent_job_store = providers.Singleton(
        provide_ddb_agent_job_store,
        table=providers.Callable(
            lambda dynamo_db: dynamo_db.table("agent_job"),
            dynamo_db,
        ),
    )
    agent_runner = providers.Singleton(provide_dummy_agent)


def prepare_app() -> AppContainer:
    """Build the agent API container from the environment."""
    container = AppContainer()
    container.config.dynamodb_endpoint_url.from_value(
        os.environ.get("DYNAMODB_ENDPOINT_URL", "http://dynamodb:8000")
    )
    container.check_dependencies()
    return container
