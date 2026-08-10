"""Opt-in test for real calculator events persisted through Runner."""

import asyncio
import os
from pathlib import Path
from uuid import uuid4

import pytest
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService

from chat import run_turn
from topic_2_agent import root_agent
from topic_2_agent.sessions import APP_NAME, USER_ID, close_session_service


@pytest.mark.live
def test_live_calculator_events_survive_service_reconstruction() -> None:
    if not os.getenv("GOOGLE_API_KEY"):
        pytest.skip("Set GOOGLE_API_KEY in topic-2/.env to run the live test.")

    async def scenario() -> None:
        database_path = Path(".test-output") / f"live-{uuid4().hex}.db"
        database_path.parent.mkdir(parents=True, exist_ok=True)
        url = f"sqlite+aiosqlite:///{database_path.resolve().as_posix()}"
        first_service = DatabaseSessionService(db_url=url)
        session = await first_service.create_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=str(uuid4())
        )
        first_runner = Runner(
            app_name=APP_NAME, agent=root_agent, session_service=first_service
        )
        answer = await run_turn(
            first_runner,
            session_id=session.id,
            text="What is 25 multiplied by 8? Use the calculator tool.",
        )
        before = await first_service.get_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=session.id
        )
        first_event_count = len(before.events)
        await close_session_service(first_service)

        second_service = DatabaseSessionService(db_url=url)
        after = await second_service.get_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=session.id
        )
        separate = await second_service.create_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=str(uuid4())
        )

        called_tools = [
            call.name for event in after.events for call in event.get_function_calls()
        ]
        responding_tools = [
            response.name
            for event in after.events
            for response in event.get_function_responses()
        ]
        assert "200" in answer
        assert "calculate" in called_tools
        assert "calculate" in responding_tools
        assert len(after.events) == first_event_count
        assert any(event.is_final_response() for event in after.events)
        assert separate.events == []
        await close_session_service(second_service)
        database_path.unlink(missing_ok=True)

    asyncio.run(scenario())
