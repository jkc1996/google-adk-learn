"""Run and inspect one Topic 4 ADK execution pattern."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from uuid import uuid4

from dotenv import load_dotenv
from google.adk.events import Event
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from topic_4_agent.config import DEFAULT_PROMPT
from topic_4_agent.registry import PATTERNS, create_pattern


APP_NAME = "topic_4_execution_patterns"
USER_ID = "local_learner"


def validate_prompt(value: str) -> str:
    """Return normalized prompt text or raise a readable validation error."""
    normalized = value.strip()
    if not normalized:
        raise ValueError("Prompt cannot be empty.")
    return normalized


def event_text(event: Event) -> str:
    """Return all text parts from one event."""
    if not event.content:
        return ""
    return "".join(part.text or "" for part in event.content.parts or [])


def event_category(event: Event) -> str:
    """Classify the learning-relevant behavior of an ADK event."""
    if event.error_code or event.error_message:
        return "error"
    if event.get_function_calls():
        return "tool_call"
    if event.get_function_responses():
        return "tool_response"
    if event.actions and event.actions.transfer_to_agent:
        return "transfer"
    if event.is_final_response():
        return "final_response"
    if event_text(event):
        return "text"
    return "other"


def print_event_timeline(events: list[Event]) -> None:
    """Print execution order, authors, calls, transfers, and responses."""
    print("\n--- Execution timeline ---")
    for number, event in enumerate(events, start=1):
        print(
            f"[{number}] category={event_category(event)} "
            f"author={event.author!r} final={event.is_final_response()}"
        )
        text = event_text(event).strip()
        if text:
            print(f"    text={text}")
        for call in event.get_function_calls():
            print(
                f"    call={call.name} "
                f"args={json.dumps(call.args, default=str)}"
            )
        for response in event.get_function_responses():
            print(
                f"    response={response.name} "
                f"result={json.dumps(response.response, default=str)}"
            )
        if event.actions and event.actions.transfer_to_agent:
            print(f"    transfer_to={event.actions.transfer_to_agent}")
        if event.error_code or event.error_message:
            print(f"    error={event.error_code}: {event.error_message}")
    print("--- End timeline ---")


async def run_pattern(pattern: str, prompt: str) -> tuple[str, list[Event], dict]:
    """Execute one fresh pattern and return final text, events, and state."""
    prompt = validate_prompt(prompt)
    agent = create_pattern(pattern)
    service = InMemorySessionService()
    session_id = str(uuid4())
    await service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session_id,
    )
    runner = Runner(app_name=APP_NAME, agent=agent, session_service=service)
    message = types.Content(role="user", parts=[types.Part(text=prompt)])
    events: list[Event] = []
    final_text = ""
    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=session_id,
        new_message=message,
    ):
        events.append(event)
        if event.is_final_response():
            candidate = event_text(event).strip()
            if candidate:
                final_text = candidate
    session = await service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session_id,
    )
    state = dict(session.state) if session else {}
    return final_text, events, state


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse a pattern name and optional project-brief prompt."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pattern", choices=PATTERNS, help="Execution pattern to run.")
    parser.add_argument(
        "prompt",
        nargs="*",
        help="Project-brief request; a shared learning prompt is used when omitted.",
    )
    return parser.parse_args(argv)


async def main_async(pattern: str, prompt: str) -> None:
    """Run one pattern and print its execution evidence."""
    if not os.getenv("GOOGLE_API_KEY"):
        print("GOOGLE_API_KEY is not configured. Add it to topic-4/.env first.")
        return
    print(f"\nTopic 4 pattern: {pattern}")
    print(f"Prompt: {prompt}")
    try:
        final_text, events, state = await run_pattern(pattern, prompt)
    except Exception as error:
        print(f"Pattern error: {error}")
        return
    print_event_timeline(events)
    print(f"\nFinal output:\n{final_text or '(No final text was produced.)'}")
    print(f"\nSession state:\n{json.dumps(state, indent=2, default=str)}")


def main(argv: list[str] | None = None) -> None:
    """Parse CLI input and run the selected pattern."""
    load_dotenv()
    args = parse_args(argv)
    prompt = " ".join(args.prompt) if args.prompt else DEFAULT_PROMPT
    asyncio.run(main_async(args.pattern, prompt))


if __name__ == "__main__":
    main()