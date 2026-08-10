"""Opt-in integration checks for real Gemini execution."""

import os

import pytest

from demo import run_pattern


pytestmark = [pytest.mark.live, pytest.mark.asyncio]


@pytest.mark.skipif(not os.getenv("GOOGLE_API_KEY"), reason="GOOGLE_API_KEY required")
@pytest.mark.parametrize(
    ("pattern", "expected_authors", "expected_state"),
    [
        ("single", {"single_brief_agent"}, {"single_brief"}),
        (
            "sequential",
            {"sequential_planner", "sequential_writer", "sequential_reviewer"},
            {"brief_plan", "brief_draft", "final_brief"},
        ),
        (
            "parallel",
            {"benefits_analyst", "risks_analyst", "questions_analyst"},
            {"benefits_analysis", "risks_analysis", "questions_analysis"},
        ),
        ("loop", {"loop_writer", "loop_reviewer"}, {"loop_draft"}),
        ("agent-tool", {"agent_tool_coordinator"}, {"coordinator_brief"}),
        ("orchestrator", {"brief_orchestrator"}, set()),
    ],
)
async def test_live_pattern_executes(
    pattern: str,
    expected_authors: set[str],
    expected_state: set[str],
) -> None:
    final_text, events, state = await run_pattern(
        pattern,
        "Create a very short brief for an internal policy assistant.",
    )
    assert final_text or state
    authors = {event.author for event in events}
    assert expected_authors <= authors
    assert expected_state <= set(state)


@pytest.mark.skipif(not os.getenv("GOOGLE_API_KEY"), reason="GOOGLE_API_KEY required")
async def test_live_agent_tool_emits_call_and_returns_to_parent() -> None:
    _, events, _ = await run_pattern(
        "agent-tool", "Create a very short brief for an internal policy assistant."
    )
    assert any(event.get_function_calls() for event in events)
    assert any(event.author == "agent_tool_coordinator" for event in events)


@pytest.mark.skipif(not os.getenv("GOOGLE_API_KEY"), reason="GOOGLE_API_KEY required")
async def test_live_orchestrator_transfers_to_writer() -> None:
    _, events, _ = await run_pattern(
        "orchestrator", "Write a new brief for an internal policy assistant."
    )
    assert any(
        event.actions and event.actions.transfer_to_agent == "orchestrated_writer"
        for event in events
    )