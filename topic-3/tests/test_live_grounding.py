"""Optional integration tests run explicitly with ``pytest -m live``."""

import os
from uuid import uuid4

import pytest
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService

from demo import (
    APP_NAME,
    USER_ID,
    classify_message,
    close_agent_resources,
    create_specialist_agent,
    run_turn,
)
from topic_3_agent.agent import (
    create_google_maps_agent,
    create_google_search_agent,
    create_maps_mcp_agent,
    create_url_context_agent,
)
from topic_3_agent.inspection import inspect_events


pytestmark = [pytest.mark.live, pytest.mark.asyncio]


async def _live_turn(agent, message: str):
    service = InMemorySessionService()
    session_id = str(uuid4())
    await service.create_session(app_name=APP_NAME, user_id=USER_ID, session_id=session_id)
    runner = Runner(app_name=APP_NAME, agent=agent, session_service=service)
    answer, events = await run_turn(runner, session_id=session_id, message=message)
    return agent, answer, events


@pytest.mark.skipif(not os.getenv("GOOGLE_API_KEY"), reason="GOOGLE_API_KEY is required")
async def test_live_search_agent() -> None:
    _, answer, events = await _live_turn(
        create_google_search_agent(),
        "Use Google Search to identify today's date and cite a source.",
    )
    result = inspect_events(events)
    assert answer
    assert "google_search" in result.grounding_types


@pytest.mark.skipif(not os.getenv("GOOGLE_API_KEY"), reason="GOOGLE_API_KEY is required")
async def test_live_two_phase_router_selects_and_runs_search() -> None:
    message = "Find a current public-web fact and cite a source."
    decision, router_events = await classify_message(message)
    assert router_events
    assert decision.route == "search"
    agent = create_specialist_agent(decision.route)
    _, answer, events = await _live_turn(agent, message)
    assert answer
    assert "google_search" in inspect_events(events).grounding_types


@pytest.mark.skipif(not os.getenv("GOOGLE_API_KEY"), reason="GOOGLE_API_KEY is required")
async def test_live_maps_agent() -> None:
    _, answer, events = await _live_turn(
        create_google_maps_agent(),
        "Use Google Maps to name two museums in Pune, India, with sources.",
    )
    result = inspect_events(events)
    assert answer
    assert "google_maps" in result.grounding_types


@pytest.mark.skipif(not os.getenv("GOOGLE_API_KEY"), reason="GOOGLE_API_KEY is required")
async def test_live_url_context_agent() -> None:
    _, answer, events = await _live_turn(
        create_url_context_agent(),
        "Summarize https://ai.google.dev/gemini-api/docs/google-search.",
    )
    result = inspect_events(events)
    assert answer
    # ADK 2.6.2 can expose URL Context results as generic web chunks while
    # omitting URL retrieval metadata. This agent has only the URL Context tool,
    # so returned sources still demonstrate a successful URL-grounded run.
    assert result.sources or result.retrieved_urls


@pytest.mark.skipif(
    not (os.getenv("GOOGLE_API_KEY") and os.getenv("GOOGLE_MAPS_API_KEY")),
    reason="Gemini and Maps API keys are required",
)
async def test_live_maps_mcp_agent() -> None:
    agent = None
    try:
        agent, answer, events = await _live_turn(
            create_maps_mcp_agent(),
            "Use search_places to find one cafe near Shaniwar Wada, Pune.",
        )
        result = inspect_events(events)
        assert answer
        assert any(call["tool"] == "search_places" for call in result.function_calls)
        assert any(
            response["tool"] == "search_places"
            for response in result.function_responses
        )
    finally:
        if agent is not None:
            await close_agent_resources(agent)