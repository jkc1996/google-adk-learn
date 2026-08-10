"""Tests for terminal selection and persistent SQLite session helpers."""

import asyncio
from pathlib import Path
from uuid import uuid4

from google.adk.events import Event
from google.adk.sessions import DatabaseSessionService
from google.genai import types

from chat import message_count, parse_menu_selection
from topic_2_agent.sessions import (
    APP_NAME,
    USER_ID,
    close_session_service,
    create_chat_session,
    get_chat_session,
    list_chat_sessions,
)


def database_service(path: Path) -> DatabaseSessionService:
    """Create a test service without touching the real demonstration database."""
    path.parent.mkdir(parents=True, exist_ok=True)
    return DatabaseSessionService(
        db_url=f"sqlite+aiosqlite:///{path.resolve().as_posix()}"
    )


def event(author: str, role: str, text: str, invocation: str) -> Event:
    """Build a serializable user or model text event."""
    return Event(
        id=str(uuid4()),
        invocation_id=invocation,
        author=author,
        content=types.Content(role=role, parts=[types.Part(text=text)]),
    )


def test_menu_selection_is_small_and_predictable() -> None:
    assert parse_menu_selection("1", 2) == 0
    assert parse_menu_selection("2", 2) == 1
    assert parse_menu_selection("N", 2) == "new"
    assert parse_menu_selection("q", 2) == "quit"
    assert parse_menu_selection("", 2) is None
    assert parse_menu_selection("3", 2) is None


def test_sessions_and_events_survive_a_new_database_service() -> None:
    async def scenario() -> None:
        database_path = Path(".test-output") / f"chat-{uuid4().hex}.db"
        first_service = database_service(database_path)
        primary = await create_chat_session(first_service)
        separate = await create_chat_session(first_service)

        await first_service.append_event(
            primary, event("user", "user", "First question", "inv-1")
        )
        await first_service.append_event(
            primary,
            event(
                "math_assistant",
                "model",
                "First answer",
                "inv-1",
            ),
        )
        await first_service.append_event(
            separate, event("user", "user", "Independent question", "inv-2")
        )
        await close_session_service(first_service)

        second_service = database_service(database_path)
        reopened_primary = await get_chat_session(second_service, primary.id)
        reopened_separate = await get_chat_session(second_service, separate.id)
        listed = await list_chat_sessions(second_service)

        assert reopened_primary is not None
        assert reopened_separate is not None
        assert message_count(reopened_primary) == 2
        assert message_count(reopened_separate) == 1
        assert [item.content.parts[0].text for item in reopened_primary.events] == [
            "First question",
            "First answer",
        ]
        assert [item.content.parts[0].text for item in reopened_separate.events] == [
            "Independent question"
        ]
        assert {session.id for session in listed} == {primary.id, separate.id}
        await close_session_service(second_service)

        database_path.unlink(missing_ok=True)

    asyncio.run(scenario())
