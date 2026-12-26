"""Agent HTTP process."""

from datetime import datetime, timezone

from fastapi import FastAPI

from agent_di.container import AppContainer, prepare_app
from agent_di.deps import AppContainerDep, get_app_container
from user.user import User


def create_app(*, container: AppContainer | None = None) -> FastAPI:
    """Build the FastAPI app and bind the process container."""
    bound = prepare_app() if container is None else container
    app = FastAPI()
    app.dependency_overrides[get_app_container] = lambda: bound

    @app.get("/health")
    def health(container: AppContainerDep) -> dict[str, str]:
        container.dynamo_db().ping()
        return {"dynamodb": "ok"}

    @app.on_event("startup")
    def seed_user() -> None:
        store = bound.agent_user_store()
        if store.get_user(user_id="user_seed") is None:
            store.put_user(
                User(
                    user_id="user_seed",
                    display_name="Seed user",
                    created_at=datetime.now(timezone.utc),
                )
            )

    return app


