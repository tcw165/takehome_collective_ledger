"""In-process worker loop. Jobs stay in DynamoDB."""

import time

from workers.di.container import WorkerContainer, prepare_app


def run_once(*, container: WorkerContainer) -> int:
    """Ping DynamoDB, then run queued conversation jobs."""
    container.dynamo_db().ping()
    return container.chat_manager().run_queued_jobs()


def main() -> None:
    """Keep the worker alive and drain queued agent jobs."""
    container = prepare_app()
    while True:
        try:
            run_once(container=container)
        except Exception as error:
            print(f"worker loop error: {error}", flush=True)
        time.sleep(1)
