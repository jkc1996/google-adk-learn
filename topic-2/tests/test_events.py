"""Tests for transcript rendering and semantic event classification."""

from uuid import uuid4

from google.adk.events import Event
from google.genai import types

from topic_2_agent.events import (
    chat_messages,
    event_category,
    event_text,
    print_event_timeline,
)


def user_event(text: str, invocation_id: str = "inv-1") -> Event:
    """Construct one persisted-style user message for deterministic tests."""
    return Event(
        id=str(uuid4()),
        invocation_id=invocation_id,
        author="user",
        content=types.Content(role="user", parts=[types.Part(text=text)]),
    )


def assistant_event(text: str, invocation_id: str = "inv-1") -> Event:
    """Construct one final assistant response for deterministic tests."""
    return Event(
        id=str(uuid4()),
        invocation_id=invocation_id,
        author="math_assistant",
        content=types.Content(role="model", parts=[types.Part(text=text)]),
    )


def test_chat_messages_select_user_and_final_assistant_text() -> None:
    events = [user_event("Hello"), assistant_event("Hi there")]

    messages = chat_messages(events)

    assert [(message.role, message.text) for message in messages] == [
        ("user", "Hello"),
        ("assistant", "Hi there"),
    ]
    assert event_text(events[1]) == "Hi there"


def test_event_categories_cover_user_final_error_and_other() -> None:
    error = Event(
        id=str(uuid4()),
        invocation_id="inv-error",
        author="math_assistant",
        error_code="MODEL_ERROR",
        error_message="safe test failure",
    )
    other = Event(
        id=str(uuid4()),
        invocation_id="inv-other",
        author="system",
        partial=True,
    )

    assert event_category(user_event("Question")) == "user_message"
    assert event_category(assistant_event("Answer")) == "final_response"
    assert event_category(error) == "error"
    assert event_category(other) == "other"


def test_tool_events_are_classified_displayed_and_hidden_from_transcript(
    capsys,
) -> None:
    call = Event(
        id=str(uuid4()),
        invocation_id="inv-tool",
        author="math_assistant",
        content=types.Content(
            role="model",
            parts=[
                types.Part(
                    function_call=types.FunctionCall(
                        id="call-1",
                        name="calculate",
                        args={
                            "first_number": 12,
                            "second_number": 4,
                            "operation": "divide",
                        },
                    )
                )
            ],
        ),
    )
    response = Event(
        id=str(uuid4()),
        invocation_id="inv-tool",
        author="math_assistant",
        content=types.Content(
            role="user",
            parts=[
                types.Part(
                    function_response=types.FunctionResponse(
                        id="call-1",
                        name="calculate",
                        response={"status": "success", "result": 3},
                    )
                )
            ],
        ),
    )

    assert event_category(call) == "function_call"
    assert event_category(response) == "function_response"
    assert chat_messages([call, response]) == []

    print_event_timeline([call, response])
    output = capsys.readouterr().out
    assert "tool=calculate" in output
    assert '"operation": "divide"' in output
    assert '"result": 3' in output
