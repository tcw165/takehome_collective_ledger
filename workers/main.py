"""In-process worker loop. Jobs stay in DynamoDB."""

import time

from worker_di.container import prepare_worker


def run_once() -> None:
    """Ping DynamoDB so the worker fails closed when the Agent Database is down."""
    container = prepare_worker()
    container.dynamo_db().ping()


def main() -> None:
    """Keep the worker alive and ping the Agent Database."""
    while True:
        run_once()
        time.sleep(5)


if __name__ == "__main__":
    main()
