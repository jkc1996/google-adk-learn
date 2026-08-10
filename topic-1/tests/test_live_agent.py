"""Opt-in integration test that makes a real Gemini request."""

import asyncio
import os

import pytest
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from topic_1_agent import root_agent


@pytest.mark.live
def test_gemini_invokes_quote_tool_and_returns_final_response() -> None:
    if not os.getenv("GOOGLE_API_KEY"):
        pytest.skip("Set GOOGLE_API_KEY in topic-1/.env to run the live test.")

    async def run_test() -> tuple[list[str], str]:
        service = InMemorySessionService()
        await service.create_session(
            app_name="topic_1_live_test",
            user_id="test_user",
            session_id="test_session",
        )
        runner = Runner(
            app_name="topic_1_live_test",
            agent=root_agent,
            session_service=service,
        )
        message = types.Content(
            role="user",
            parts=[types.Part(text="Quote 2 units of product KB-100 with no discount.")],
        )
        called_tools: list[str] = []
        final_text = ""
        async for event in runner.run_async(
            user_id="test_user",
            session_id="test_session",
            new_message=message,
        ):
            called_tools.extend(call.name for call in event.get_function_calls())
            if event.is_final_response() and event.content:
                final_text = "".join(
                    part.text or "" for part in (event.content.parts or [])
                )
        return called_tools, final_text

    called_tools, final_text = asyncio.run(run_test())

    assert "calculate_order_quote" in called_tools
    assert final_text.strip()

