"""Offline CLI and event-formatting tests."""
import pytest
from google.adk.events import Event, EventActions
from demo import event_category, parse_args, validate_prompt
from topic_5_workflows.registry import create_workflow

def test_prompt_validation():
    assert validate_prompt("  create a brief  ") == "create a brief"
    with pytest.raises(ValueError, match="cannot be empty"):
        validate_prompt("   ")

def test_cli_validation():
    assert parse_args(["conditional", "review:", "a brief"]).workflow == "conditional"
    with pytest.raises(SystemExit):
        parse_args(["unknown"])
    with pytest.raises(ValueError, match="Unknown workflow"):
        create_workflow("unknown")

def test_event_categories_expose_workflow_activity():
    route = Event(author="classifier", actions=EventActions(route="create"), output="request")
    output = Event(author="writer", output={"brief": "draft"})
    assert event_category(route) == "route"
    assert event_category(output) == "node_output"
