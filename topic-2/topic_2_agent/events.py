"""Convert ADK events into readable chat history and learning timelines."""

from dataclasses import dataclass
import json
from typing import Literal, Sequence

from google.adk.events import Event


MessageRole = Literal["user", "assistant"]


@dataclass(frozen=True)
class ChatMessage:
    """A frontend-style message derived from one persisted ADK event."""

    role: MessageRole
    text: str


def event_text(event: Event) -> str:
    """Join every textual content part in an event safely.

    Args:
        event: Runner-produced or persisted ADK event.

    Returns:
        Combined text, or an empty string for events containing no text.
    """
    if not event.content or not event.content.parts:
        return ""
    return "".join(part.text or "" for part in event.content.parts)


def event_category(event: Event) -> str:
    """Return a concise semantic category for an ADK event.

    Args:
        event: Event to classify for the ``/events`` learning display.

    Returns:
        One of ``error``, ``function_call``, ``function_response``,
        ``user_message``, ``final_response``, ``agent_text``, or ``other``.
    """
    if event.error_code or event.error_message:
        return "error"
    if event.get_function_calls():
        return "function_call"
    if event.get_function_responses():
        return "function_response"
    if event.author == "user":
        return "user_message"
    if event.is_final_response():
        return "final_response"
    if event_text(event):
        return "agent_text"
    return "other"


def chat_messages(events: Sequence[Event]) -> list[ChatMessage]:
    """Select user and final assistant messages from raw session history.

    Args:
        events: Chronological events stored on a session.

    Returns:
        Simplified messages suitable for rendering as a conversation. Internal
        model/control events are intentionally omitted from normal chat view.
    """
    messages: list[ChatMessage] = []
    for event in events:
        text = event_text(event).strip()
        if not text:
            continue
        if event.author == "user":
            messages.append(ChatMessage(role="user", text=text))
        elif event.is_final_response():
            messages.append(ChatMessage(role="assistant", text=text))
    return messages


def print_transcript(events: Sequence[Event]) -> None:
    """Print a session's persisted user/assistant conversation.

    Args:
        events: Chronological events loaded from ``Session.events``.

    Returns:
        None. Human-readable messages are written to standard output.
    """
    messages = chat_messages(events)
    if not messages:
        print("(This chat has no messages yet.)")
        return
    for message in messages:
        label = "You" if message.role == "user" else "Agent"
        print(f"{label}: {message.text}\n")


def print_event_timeline(events: Sequence[Event]) -> None:
    """Print the raw event chronology behind the selected chat thread.

    Args:
        events: Events retrieved from the persistent session service.

    Returns:
        None. Event metadata and text are printed for inspection.
    """
    print("\n--- Persisted ADK events ---")
    if not events:
        print("(No events have been stored.)")
        return
    for index, event in enumerate(events, start=1):
        print(
            f"[{index}] category={event_category(event)} "
            f"author={event.author!r} final={event.is_final_response()}"
        )
        print(f"    event_id={event.id}")
        print(f"    invocation_id={event.invocation_id}")
        text = event_text(event).strip()
        if text:
            print(f"    text={text}")
        for call in event.get_function_calls():
            print(f"    tool={call.name}")
            print(f"    arguments={json.dumps(call.args, default=str, sort_keys=True)}")
        for response in event.get_function_responses():
            print(f"    tool={response.name}")
            print(
                "    result="
                f"{json.dumps(response.response, default=str, sort_keys=True)}"
            )
        if event.error_code or event.error_message:
            print(f"    error={event.error_code}: {event.error_message}")
    print("--- End events ---\n")
