"""Persistent session-service helpers for the terminal chat."""

from pathlib import Path
from uuid import uuid4

from google.adk.sessions import (
    BaseSessionService,
    DatabaseSessionService,
    Session,
)

APP_NAME = "topic_2_persistent_chat"
USER_ID = "local_learning_user"
DATA_DIRECTORY = Path(__file__).resolve().parents[1] / "data"
DATABASE_PATH = DATA_DIRECTORY / "session.db"


def create_session_service() -> DatabaseSessionService:
    """Open the single SQLite database used by every program invocation.

    Returns:
        A relational ADK session service connected to ``data/session.db``.
        Recreating this object does not erase data because SQLite owns the
        durable session and event records.
    """
    DATA_DIRECTORY.mkdir(parents=True, exist_ok=True)
    database_url = f"sqlite+aiosqlite:///{DATABASE_PATH.as_posix()}"
    return DatabaseSessionService(db_url=database_url)


async def create_chat_session(
    service: BaseSessionService,
) -> Session:
    """Create and persist a new independent chat thread.

    Args:
        service: Database service responsible for durable session storage.

    Returns:
        Newly created session with a random UUID and empty event history.
    """
    return await service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=str(uuid4()),
    )


async def get_chat_session(
    service: BaseSessionService,
    session_id: str,
) -> Session | None:
    """Retrieve one persisted chat thread and its stored events.

    Args:
        service: Database service from which the session is loaded.
        session_id: Identifier selected from the terminal menu.

    Returns:
        Matching session, or ``None`` if it no longer exists.
    """
    return await service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session_id,
    )


async def list_chat_sessions(service: BaseSessionService) -> list[Session]:
    """List all local chat threads in most-recently-updated order.

    Args:
        service: Database service used to list and retrieve sessions.

    Returns:
        Sessions with full event history, ordered newest first. The list API
        returns lightweight records, so each session is retrieved before its
        message count is displayed.
    """
    response = await service.list_sessions(app_name=APP_NAME, user_id=USER_ID)
    sessions: list[Session] = []
    for summary in response.sessions:
        full_session = await get_chat_session(service, summary.id)
        if full_session is not None:
            sessions.append(full_session)
    return sorted(sessions, key=lambda item: item.last_update_time, reverse=True)


async def close_session_service(service: BaseSessionService) -> None:
    """Release SQLAlchemy connections without deleting persisted records."""
    close = getattr(service, "close", None)
    if close is not None:
        await close()
