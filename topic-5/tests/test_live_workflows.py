"""Opt-in integration tests that consume Gemini quota."""
import os
import pytest
from demo import run_workflow

pytestmark = pytest.mark.live

@pytest.mark.parametrize("name", ["fixed", "conditional", "parallel", "loop"])
@pytest.mark.asyncio
async def test_live_workflow_produces_output(name):
    if not os.getenv("GOOGLE_API_KEY"):
        pytest.skip("GOOGLE_API_KEY is not configured")
    output, events = await run_workflow(name, "create: Create a brief for an internal policy assistant.")
    assert output
    assert events
