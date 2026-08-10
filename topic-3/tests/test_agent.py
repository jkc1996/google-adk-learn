"""Deterministic configuration tests for routing and grounding agents."""

import pytest
from pydantic import ValidationError

from topic_3_agent.agent import (
    MAPS_MCP_TOOL_NAMES,
    MODEL_NAME,
    RoutingDecision,
    create_google_maps_agent,
    create_google_search_agent,
    create_maps_mcp_agent,
    create_maps_mcp_toolset,
    create_routing_agent,
    create_url_context_agent,
    root_agent,
)


def test_routing_decision_accepts_every_supported_route() -> None:
    for route in ("search", "maps", "url", "mcp", "clarify"):
        assert RoutingDecision(route=route, reason="test").route == route


def test_routing_decision_rejects_unknown_route_and_empty_reason() -> None:
    with pytest.raises(ValidationError):
        RoutingDecision(route="unknown", reason="test")
    with pytest.raises(ValidationError):
        RoutingDecision(route="search", reason="")


def test_root_agent_is_a_tool_free_structured_classifier() -> None:
    assert root_agent.name == "grounding_request_classifier"
    assert root_agent.tools == []
    assert root_agent.sub_agents == []
    assert root_agent.output_schema is RoutingDecision
    assert root_agent.output_key == "routing_decision"
    assert create_routing_agent().sub_agents == []


def test_native_specialists_use_25_and_exactly_one_tool() -> None:
    expected = [
        (create_google_search_agent(), "google_search"),
        (create_google_maps_agent(), "google_maps"),
        (create_url_context_agent(), "url_context"),
    ]
    assert MODEL_NAME == "gemini-2.5-flash"
    for agent, tool_name in expected:
        assert agent.model == MODEL_NAME
        assert agent.sub_agents == []
        assert [tool.name for tool in agent.tools] == [tool_name]


def test_mcp_missing_key_fails_without_affecting_native_agents(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GOOGLE_MAPS_API_KEY", raising=False)
    with pytest.raises(ValueError, match="GOOGLE_MAPS_API_KEY"):
        create_maps_mcp_toolset()
    assert create_google_search_agent().tools[0].name == "google_search"


def test_maps_mcp_agent_receives_runtime_date_context() -> None:
    pytest.importorskip("mcp")
    agent = create_maps_mcp_agent("safe-test-key")
    assert "Current local date and time:" in agent.instruction
    assert "next 10 days" in agent.instruction

def test_maps_mcp_agent_contains_only_filtered_mcp_toolset() -> None:
    pytest.importorskip("mcp")
    agent = create_maps_mcp_agent("safe-test-key")
    assert agent.model == MODEL_NAME
    assert agent.sub_agents == []
    assert len(agent.tools) == 1
    toolset = agent.tools[0]
    assert toolset.tool_filter == MAPS_MCP_TOOL_NAMES
    assert toolset._connection_params.url == "https://mapstools.googleapis.com/mcp"
    assert toolset._connection_params.headers["X-Goog-Api-Key"] == "safe-test-key"