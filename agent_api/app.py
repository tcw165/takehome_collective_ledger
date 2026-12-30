"""Agent HTTP process."""

from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from agent_api.di.container import AppContainer, prepare_app
from agent_api.di.deps import AppContainerDep, get_app_container
from models.agent_job.agent_job import AgentJob
from models.conversation.conversation import Conversation
from models.message.message import Message
from models.user.user import User


class CreateConversationBody(BaseModel):
    """Optional title for a new conversation."""

    title: str = "Money"


class PostMessageBody(BaseModel):
    """User text for one chat turn."""

    text: str = Field(min_length=1)


def create_app(*, container: AppContainer | None = None) -> FastAPI:
    """Build the FastAPI app and bind the process container."""
    bound = prepare_app() if container is None else container
    app = FastAPI()
    app.dependency_overrides[get_app_container] = lambda: bound

    @app.get("/health")
    async def health(container: AppContainerDep) -> dict[str, str]:
        dynamo_db = container.dynamo_db()
        temporal_client = container.temporal_client()
        dynamo_db.ping()
        await temporal_client.get()
        return {"dynamodb": "ok", "temporal": "ok"}

    @app.post("/conversations")
    def create_conversation(
        container: AppContainerDep,
        body: CreateConversationBody | None = None,
    ) -> dict[str, object]:
        agent_user_store = container.agent_user_store()
        chat_manager = container.chat_manager()
        user = agent_user_store.get_seeded_user()
        title = "Money" if body is None else body.title
        conversation = chat_manager.create_conversation(
            user_id=user.user_id,
            title=title,
        )
        return _conversation_body(conversation)

    @app.get("/conversations")
    def list_conversations(container: AppContainerDep) -> dict[str, object]:
        agent_user_store = container.agent_user_store()
        chat_manager = container.chat_manager()
        user = agent_user_store.get_seeded_user()
        rows = chat_manager.list_conversations(user_id=user.user_id)
        return {"conversations": [_conversation_body(row) for row in rows]}

    @app.get("/conversations/{conversation_id}/messages")
    def list_messages(
        conversation_id: str,
        container: AppContainerDep,
        limit: int = 50,
        cursor: str | None = None,
    ) -> dict[str, object]:
        agent_user_store = container.agent_user_store()
        chat_manager = container.chat_manager()
        user = agent_user_store.get_seeded_user()
        conversation = chat_manager.get_conversation(
            user_id=user.user_id,
            conversation_id=conversation_id,
        )
        if conversation is None:
            raise HTTPException(status_code=404, detail="conversation not found")
        page = chat_manager.list_messages(
            user_id=user.user_id,
            conversation_id=conversation_id,
            limit=limit,
            cursor=cursor,
        )
        return {
            "messages": [_message_body(row) for row in page.messages],
            "next_cursor": page.next_cursor,
        }

    @app.post("/conversations/{conversation_id}/messages")
    async def post_message(
        conversation_id: str,
        body: PostMessageBody,
        container: AppContainerDep,
    ) -> dict[str, object]:
        agent_user_store = container.agent_user_store()
        chat_manager = container.chat_manager()
        agent_job_scheduler = container.agent_job_scheduler()
        user = agent_user_store.get_seeded_user()
        try:
            message, job = chat_manager.post_user_message(
                user_id=user.user_id,
                conversation_id=conversation_id,
                text=body.text,
            )
        except LookupError as error:
            raise HTTPException(status_code=404, detail=str(error)) from error
        await agent_job_scheduler.start(
            user_id=user.user_id,
            conversation_id=conversation_id,
            execution_id=job.job_id,
        )
        return {
            "message": _message_body(message),
            "job": _job_body(job),
        }

    @app.get("/conversations/{conversation_id}/job")
    def get_job(
        conversation_id: str,
        container: AppContainerDep,
    ) -> dict[str, object]:
        agent_user_store = container.agent_user_store()
        chat_manager = container.chat_manager()
        user = agent_user_store.get_seeded_user()
        conversation = chat_manager.get_conversation(
            user_id=user.user_id,
            conversation_id=conversation_id,
        )
        if conversation is None:
            raise HTTPException(status_code=404, detail="conversation not found")
        job = chat_manager.get_job_by_conversation(
            conversation_id=conversation_id,
        )
        if job is None:
            raise HTTPException(status_code=404, detail="job not found")
        return _job_body(job)

    @app.on_event("startup")
    def seed_user() -> None:
        agent_user_store = bound.agent_user_store()
        if agent_user_store.get_user(user_id="user_seed") is None:
            agent_user_store.put_user(
                User(
                    user_id="user_seed",
                    display_name="Seed user",
                    created_at=datetime.now(timezone.utc),
                )
            )

    return app


def _conversation_body(conversation: Conversation) -> dict[str, object]:
    return {
        "conversation_id": conversation.conversation_id,
        "user_id": conversation.user_id,
        "title": conversation.title,
        "status": conversation.status.value,
        "created_at": conversation.created_at.isoformat(),
    }


def _message_body(message: Message) -> dict[str, object]:
    return {
        "message_id": message.message_id,
        "conversation_id": message.conversation_id,
        "user_id": message.user_id,
        "role": message.role.value,
        "text": message.text,
        "created_at": message.created_at.isoformat(),
    }


def _job_body(job: AgentJob) -> dict[str, object]:
    return {
        "job_id": job.job_id,
        "conversation_id": job.conversation_id,
        "user_id": job.user_id,
        "status": job.status.value,
        "from_message": job.from_message,
    }
