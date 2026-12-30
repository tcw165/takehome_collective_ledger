"""Process composition root for the agent API."""

import os

from dependency_injector import containers, providers

from agents_platform.agent_tools.ledger_tools.ledger_tools import provide_ledger_tools
from agents_platform.agents.in_code.money_guide.agent import provide_money_guide
from agents_platform.chat_manager.store.store_chat_manager import provide_store_chat_manager
from agents_platform.clients.dynamo_db.boto.boto_dynamo_db import provide_boto_dynamo_db
from agents_platform.clients.ledger_api.http.http_ledger_api import provide_http_ledger_api
from agents_platform.clients.openai.http.http_openai import provide_http_openai
from agents_platform.clients.agent_job_scheduler.temporal.temporal_agent_job_scheduler import (
    provide_temporal_agent_job_scheduler,
)
from agents_platform.clients.temporal.sdk.sdk_temporal_client import provide_sdk_temporal_client
from agents_platform.stores.agent_job_store.ddb.ddb_agent_job_store import provide_ddb_agent_job_store
from agents_platform.stores.agent_user_store.ddb.ddb_agent_user_store import provide_ddb_agent_user_store
from agents_platform.stores.messaging_store.ddb.ddb_messaging_store import provide_ddb_messaging_store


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
    ledger_api = providers.Singleton(
        provide_http_ledger_api,
        ledger_api_url=config.ledger_api_url,
    )
    ledger_tools = providers.Singleton(
        provide_ledger_tools,
        ledger_api=ledger_api,
    )
    openai_chat = providers.Singleton(
        provide_http_openai,
        api_key=config.openai_api_key,
    )
    temporal_client = providers.Singleton(
        provide_sdk_temporal_client,
        address=config.temporal_address,
        namespace=config.temporal_namespace,
        api_key=config.temporal_api_key,
    )
    agent_job_scheduler = providers.Singleton(
        provide_temporal_agent_job_scheduler,
        client=temporal_client,
        task_queue=config.temporal_agent_queue,
    )
    agent_runner = providers.Singleton(
        provide_money_guide,
        ledger_tools=ledger_tools,
        openai_chat=openai_chat,
    )
    chat_manager = providers.Singleton(
        provide_store_chat_manager,
        messaging_store=messaging_store,
        agent_job_store=agent_job_store,
        agent_runner=agent_runner,
    )


def prepare_app() -> AppContainer:
    """Build the agent API container from the environment."""
    container = AppContainer()
    container.config.dynamodb_endpoint_url.from_value(
        os.environ.get("DYNAMODB_ENDPOINT_URL", "http://dynamodb:8000")
    )
    container.config.ledger_api_url.from_value(
        os.environ.get("LEDGER_API_URL", "http://ledger_api:8000")
    )
    container.config.temporal_address.from_value(os.environ.get("TEMPORAL_ADDRESS", ""))
    container.config.temporal_namespace.from_value(
        os.environ.get("TEMPORAL_NAMESPACE", "default")
    )
    container.config.temporal_api_key.from_value(os.environ.get("TEMPORAL_API_KEY", ""))
    container.config.temporal_agent_queue.from_value(
        os.environ.get("TEMPORAL_AGENT_QUEUE", "agent_run")
    )
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if api_key:
        container.config.openai_api_key.from_value(api_key)
    else:
        container.openai_chat.override(None)
    container.check_dependencies()
    return container
