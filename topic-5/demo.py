"""Run and inspect one Topic 5 node-based workflow."""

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

from topic_5_workflows.config import DEFAULT_PROMPT
from topic_5_workflows.registry import WORKFLOWS, create_workflow


APP_NAME = "topic_5_node_workflows"
USER_ID = "local_learner"


def validate_prompt(value: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError("Prompt cannot be empty.")
    return normalized


def event_text(event: Event) -> str:
    if not event.content:
        return ""
    return "".join(part.text or "" for part in event.content.parts or [])


def event_category(event: Event) -> str:
    if event.error_code or event.error_message:
        return "error"
    if event.actions and event.actions.route is not None:
        return "route"
    if event.output is not None:
        return "node_output"
    if event.is_final_response():
        return "final_response"
    if event_text(event):
        return "text"
    return "other"


def node_path(event: Event) -> str:
    info = getattr(event, "node_info", None)
    return getattr(info, "node_path", "") if info else ""


def print_event_timeline(events: list[Event]) -> None:
    print("\n--- Node execution timeline ---")
    for number, event in enumerate(events, start=1):
        print(
            f"[{number}] category={event_category(event)} "
            f"author={event.author!r} node={node_path(event)!r}"
        )
        if event.actions and event.actions.route is not None:
            print(f"    route={event.actions.route!r}")
        if event.output is not None:
            print(f"    output={json.dumps(event.output, default=str)}")
        text = event_text(event).strip()
        if text:
            print(f"    text={text}")
        if event.error_code or event.error_message:
            print(f"    error={event.error_code}: {event.error_message}")
    print("--- End timeline ---")


async def run_workflow(name: str, prompt: str) -> tuple[object, list[Event]]:
    workflow = create_workflow(name)
    service = InMemorySessionService()
    session_id = str(uuid4())
    await service.create_session(app_name=APP_NAME, user_id=USER_ID, session_id=session_id)
    runner = Runner(app_name=APP_NAME, agent=workflow, session_service=service)
    message = types.Content(role="user", parts=[types.Part(text=validate_prompt(prompt))])
    events: list[Event] = []
    final_output: object = None
    async for event in runner.run_async(
        user_id=USER_ID, session_id=session_id, new_message=message
    ):
        events.append(event)
        if event.output is not None:
            final_output = event.output
        elif event.is_final_response() and event_text(event).strip():
            final_output = event_text(event).strip()
    return final_output, events


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workflow", choices=WORKFLOWS)
    parser.add_argument("prompt", nargs="*")
    return parser.parse_args(argv)


async def main_async(name: str, prompt: str) -> None:
    if not os.getenv("GOOGLE_API_KEY"):
        print("GOOGLE_API_KEY is not configured. Add it to topic-5/.env first.")
        return
    print(f"\nTopic 5 workflow: {name}\nPrompt: {prompt}")
    try:
        output, events = await run_workflow(name, prompt)
    except Exception as error:
        print(f"Workflow error: {error}")
        return
    print_event_timeline(events)
    print(f"\nFinal output:\n{json.dumps(output, indent=2, default=str)}")


def main(argv: list[str] | None = None) -> None:
    load_dotenv()
    args = parse_args(argv)
    prompt = " ".join(args.prompt) if args.prompt else DEFAULT_PROMPT
    asyncio.run(main_async(args.workflow, prompt))


if __name__ == "__main__":
    main()
