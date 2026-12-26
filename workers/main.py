"""In-process worker loop. Jobs stay in DynamoDB."""

import time

from worker_di.container import prepare_worker


def run_once() -> int:
    """Ping DynamoDB, then run queued conversation jobs."""
    container = prepare_worker()
    container.dynamo_db().ping()
    return container.chat_manager().run_queued_jobs()


def main() -> None:
    """Keep the worker alive and drain queued agent jobs."""
    while True:
        try:
            run_once()
        except Exception as error:
            print(f"worker loop error: {error}", flush=True)
        time.sleep(1)


if __name__ == "__main__":
    main()
