"""Offline tests for CLI validation and event inspection."""

import pytest
from google.adk.events import Event, EventActions
from google.genai import types

from demo import event_category, event_text, parse_args, validate_prompt
from topic_4_agent.registry import create_pattern


def test_validate_prompt_strips_text_and_rejects_empty() -> None:
    assert validate_prompt("  build a brief  ") == "build a brief"
    with pytest.raises(ValueError, match="cannot be empty"):
        validate_prompt("   ")


def test_parse_args_accepts_pattern_and_prompt_words() -> None:
    args = parse_args(["sequential", "create", "a", "brief"])
    assert args.pattern == "sequential"
    assert args.prompt == ["create", "a", "brief"]


def test_parse_args_rejects_unknown_pattern() -> None:
    with pytest.raises(SystemExit):
        parse_args(["unknown"])
    with pytest.raises(ValueError, match="Unknown pattern"):
        create_pattern("unknown")


def test_event_helpers_distinguish_text_tool_and_transfer() -> None:
    text_event = Event(
        id="text",
        invocation_id="inv",
        author="writer",
        content=types.Content(role="model", parts=[types.Part(text="draft")]),
    )
    call_event = Event(
        id="call",
        invocation_id="inv",
        author="coordinator",
        content=types.Content(
            role="model",
            parts=[types.Part(function_call=types.FunctionCall(
                id="call-1", name="specialist", args={"request": "brief"}
            ))],
        ),
    )
    transfer_event = Event(
        id="transfer",
        invocation_id="inv",
        author="orchestrator",
        actions=EventActions(transfer_to_agent="orchestrated_writer"),
    )
    assert event_text(text_event) == "draft"
    assert event_category(text_event) == "final_response"
    assert event_category(call_event) == "tool_call"
    assert event_category(transfer_event) == "transfer"