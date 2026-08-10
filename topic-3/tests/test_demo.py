"""Tests for network-free two-phase terminal helpers."""

import asyncio

import pytest
from google.adk.agents import LlmAgent

import demo
from demo import (
    apply_routing_safeguards,
    build_routing_message,
    classify_message,
    close_agent_resources,
    create_specialist_agent,
    needs_specialist_followup,
    validate_credentials,
    validate_message,
)
from topic_3_agent.agent import RoutingDecision
from topic_3_agent.inspection import InspectionResult


def test_validate_message() -> None:
    assert validate_message("  hello  ") == "hello"
    assert validate_message("   ") is None


def test_router_requires_only_gemini_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_MAPS_API_KEY", raising=False)
    assert "GOOGLE_API_KEY" in validate_credentials()
    monkeypatch.setenv("GOOGLE_API_KEY", "test-gemini-key")
    assert validate_credentials() is None


def test_complete_url_deterministically_overrides_model_route() -> None:
    original = RoutingDecision(route="search", reason="model chose search")
    decision = apply_routing_safeguards(
        "Summarize https://example.test/docs.", original
    )
    assert decision.route == "url"
    assert "URL" in decision.reason


def test_non_url_keeps_model_decision() -> None:
    original = RoutingDecision(route="maps", reason="place request")
    assert apply_routing_safeguards("Museums in Pune", original) is original


def test_specialist_factory_is_lazy_and_validated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("GOOGLE_MAPS_API_KEY", raising=False)
    assert create_specialist_agent("search").tools[0].name == "google_search"
    with pytest.raises(ValueError, match="GOOGLE_MAPS_API_KEY"):
        create_specialist_agent("mcp")
    with pytest.raises(ValueError, match="No specialist"):
        create_specialist_agent("clarify")


def test_mcp_factory_accepts_explicit_key() -> None:
    pytest.importorskip("mcp")
    agent = create_specialist_agent("mcp", maps_api_key="safe-test-key")
    assert agent.name == "google_maps_mcp_agent"


def test_classifier_validates_model_json_and_applies_url_override(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_run_turn(*args, **kwargs):
        return '{"route":"search","reason":"public web"}', ["router-event"]

    monkeypatch.setattr(demo, "run_turn", fake_run_turn)
    decision, events = asyncio.run(
        classify_message("Read https://example.test/article")
    )
    assert decision.route == "url"
    assert events == ["router-event"]


def test_classifier_rejects_malformed_model_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fake_run_turn(*args, **kwargs):
        return '{"route":"not-real","reason":"bad"}', []

    monkeypatch.setattr(demo, "run_turn", fake_run_turn)
    with pytest.raises(RuntimeError, match="invalid decision"):
        asyncio.run(classify_message("hello"))


def test_closing_native_agent_is_a_no_op() -> None:
    agent = LlmAgent(name="native", model="gemini-2.5-flash", tools=[])
    asyncio.run(close_agent_resources(agent))

def test_routing_message_includes_recent_specialist_context() -> None:
    message = build_routing_message(
        "today is 10 Aug 2026",
        previous_route="mcp",
        previous_user_message="Weather five days from now?",
        previous_agent_response="Please provide the current date?",
    )
    assert "Previous route: mcp" in message
    assert "Please provide the current date?" in message
    assert "today is 10 Aug 2026" in message


def test_specialist_clarification_requests_one_turn_route_affinity() -> None:
    assert needs_specialist_followup(
        "Please provide the current date?", InspectionResult()
    )
    grounded = InspectionResult(grounding_types={"google_search"})
    assert not needs_specialist_followup("Would you like more details?", grounded)
    assert not needs_specialist_followup("Here is the answer.", InspectionResult())