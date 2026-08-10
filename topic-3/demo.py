"""Run Topic 3 with a tool-free classifier and isolated specialist calls."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import inspect
import os
from pathlib import Path
import re
from uuid import uuid4

from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from pydantic import ValidationError

from topic_3_agent.agent import (
    MODEL_NAME,
    RoutingDecision,
    create_google_maps_agent,
    create_google_search_agent,
    create_maps_mcp_agent,
    create_routing_agent,
    create_url_context_agent,
)
from topic_3_agent.inspection import (
    event_text,
    inspect_events,
    print_event_timeline,
    print_inspection,
)
from topic_3_agent.report import write_report


APP_NAME = "topic_3_grounding_learning"
ROUTER_APP_NAME = f"{APP_NAME}_router"
SPECIALIST_APP_NAME = f"{APP_NAME}_specialists"
USER_ID = "local_learner"
COMPLETE_URL_PATTERN = re.compile(r"https?://[^\s]+", re.IGNORECASE)

AGENT_FACTORIES: dict[str, Callable[[], LlmAgent]] = {
    "search": create_google_search_agent,
    "maps": create_google_maps_agent,
    "url": create_url_context_agent,
    "mcp": create_maps_mcp_agent,
}


def validate_message(value: str) -> str | None:
    """Return stripped user text, or ``None`` when input is empty."""
    normalized = value.strip()
    return normalized or None


def validate_credentials() -> str | None:
    """Return an error when the classifier and specialists cannot use Gemini."""
    if not os.getenv("GOOGLE_API_KEY"):
        return "GOOGLE_API_KEY is not configured. Add it to topic-3/.env first."
    return None


def apply_routing_safeguards(
    message: str,
    decision: RoutingDecision,
) -> RoutingDecision:
    """Apply deterministic constraints after the model's semantic decision."""
    if COMPLETE_URL_PATTERN.search(message):
        return RoutingDecision(
            route="url",
            reason="A complete URL was supplied, so URL Context takes priority.",
        )
    return decision


def create_specialist_agent(
    route: str,
    *,
    maps_api_key: str | None = None,
) -> LlmAgent:
    """Lazily construct one independent specialist for a validated route."""
    factory = AGENT_FACTORIES.get(route)
    if factory is None:
        raise ValueError(f"No specialist is available for route {route!r}.")
    if route == "mcp":
        key = maps_api_key if maps_api_key is not None else os.getenv(
            "GOOGLE_MAPS_API_KEY"
        )
        if not key:
            raise ValueError(
                "The mcp route requires GOOGLE_MAPS_API_KEY and the Maps "
                "Grounding Lite API. Add the key to topic-3/.env first."
            )
        return create_maps_mcp_agent(key)
    return factory()


async def run_turn(
    runner: Runner,
    *,
    session_id: str,
    message: str,
) -> tuple[str, list]:
    """Run one message and retain every emitted ADK event."""
    events = []
    final_answer = ""
    content = types.Content(role="user", parts=[types.Part(text=message)])
    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=session_id,
        new_message=content,
    ):
        events.append(event)
        if event.is_final_response():
            final_answer = event_text(event).strip()
    return final_answer, events


def build_routing_message(
    message: str,
    *,
    previous_route: str | None = None,
    previous_user_message: str | None = None,
    previous_agent_response: str | None = None,
) -> str:
    """Add bounded recent context so the classifier can recognize follow-ups."""
    if previous_route is None:
        return message
    return f"""Recent conversation context:
Previous route: {previous_route}
Previous user message: {(previous_user_message or "none")[-1000:]}
Previous specialist response: {(previous_agent_response or "none")[-1000:]}

New user message:
{message}

Classify the new message. Continue the previous route when it answers the
specialist or clearly follows the same task; otherwise select the new route.
"""


async def classify_message(
    message: str,
    *,
    previous_route: str | None = None,
    previous_user_message: str | None = None,
    previous_agent_response: str | None = None,
) -> tuple[RoutingDecision, list]:
    """Classify one turn in a fresh tool-free run with recent context."""
    service = InMemorySessionService()
    session_id = str(uuid4())
    await service.create_session(
        app_name=ROUTER_APP_NAME,
        user_id=USER_ID,
        session_id=session_id,
    )
    runner = Runner(
        app_name=ROUTER_APP_NAME,
        agent=create_routing_agent(),
        session_service=service,
    )
    routing_message = build_routing_message(
        message,
        previous_route=previous_route,
        previous_user_message=previous_user_message,
        previous_agent_response=previous_agent_response,
    )
    final_text, events = await run_turn(
        runner,
        session_id=session_id,
        message=routing_message,
    )
    if not final_text:
        raise RuntimeError("The routing model produced no decision.")
    try:
        decision = RoutingDecision.model_validate_json(final_text)
    except ValidationError as error:
        raise RuntimeError(
            f"The routing model produced an invalid decision: {error}"
        ) from error
    return apply_routing_safeguards(message, decision), events


def needs_specialist_followup(answer: str, inspection_result) -> bool:
    """Return whether the next reply should bypass routing for one turn."""
    return bool(
        answer.rstrip().endswith("?")
        and not inspection_result.is_grounded
        and not inspection_result.function_calls
    )


async def close_agent_resources(agent: LlmAgent) -> None:
    """Close closeable resources owned by an agent and any nested children."""
    agents = [agent, *agent.sub_agents]
    for current_agent in agents:
        for tool in current_agent.tools:
            close = getattr(tool, "close", None)
            if close is None:
                continue
            result = close()
            if inspect.isawaitable(result):
                await result


def print_routing_history(history: list[RoutingDecision]) -> None:
    """Print the validated decision made for each processed user turn."""
    print("\n--- Routing decisions ---")
    if not history:
        print("(No routing decisions yet.)")
    for number, decision in enumerate(history, start=1):
        print(f"[{number}] route={decision.route} reason={decision.reason}")
        if decision.clarification_question:
            print(f"    clarification={decision.clarification_question}")
    print("--- End routing decisions ---\n")


async def main_async() -> None:
    """Start a chat using independent classifier and specialist executions."""
    load_dotenv()
    credential_error = validate_credentials()
    if credential_error:
        print(credential_error)
        return

    print("\nTopic 3 Two-Phase Grounding Router")
    print(f"Model: {MODEL_NAME}")
    print("Available specialists: search, maps, url, mcp (when configured)")
    if not os.getenv("GOOGLE_MAPS_API_KEY"):
        print("Maps MCP specialist: unavailable (optional key not configured)")
    print("Commands: /events shows routing and specialist events; /exit quits.\n")

    specialist_service = InMemorySessionService()
    specialist_sessions: dict[str, str] = {}
    routing_history: list[RoutingDecision] = []
    specialist_events: list = []
    previous_route: str | None = None
    previous_user_message: str | None = None
    previous_agent_response: str | None = None
    pending_route: str | None = None

    while True:
        try:
            raw = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print("\nClosing the demo.")
            break
        message = validate_message(raw)
        if message is None:
            print("Please enter a question, /events, or /exit.")
            continue
        if message.lower() == "/exit":
            break
        if message.lower() == "/events":
            print_routing_history(routing_history)
            print_event_timeline(specialist_events)
            continue

        if pending_route is not None:
            decision = RoutingDecision(
                route=pending_route,
                reason="Continuing the specialist that requested this follow-up.",
            )
            pending_route = None
        else:
            try:
                decision, _router_events = await classify_message(
                    message,
                    previous_route=previous_route,
                    previous_user_message=previous_user_message,
                    previous_agent_response=previous_agent_response,
                )
            except Exception as error:
                print(f"Routing error: {error}\n")
                continue

        routing_history.append(decision)
        print(f"\nSelected route: {decision.route}")
        print(f"Routing reason: {decision.reason}")

        if decision.route == "clarify":
            question = decision.clarification_question or (
                "Could you provide more detail so I can select the right specialist?"
            )
            print(f"Agent: {question}\n")
            continue

        agent = None
        try:
            agent = create_specialist_agent(decision.route)
            session_id = specialist_sessions.get(decision.route)
            if session_id is None:
                session_id = str(uuid4())
                specialist_sessions[decision.route] = session_id
                await specialist_service.create_session(
                    app_name=SPECIALIST_APP_NAME,
                    user_id=USER_ID,
                    session_id=session_id,
                )
            runner = Runner(
                app_name=SPECIALIST_APP_NAME,
                agent=agent,
                session_service=specialist_service,
            )
            answer, turn_events = await run_turn(
                runner,
                session_id=session_id,
                message=message,
            )
        except Exception as error:
            print(f"Specialist error: {error}\n")
            continue
        finally:
            if agent is not None:
                await close_agent_resources(agent)

        specialist_events.extend(turn_events)
        print(f"\nAgent: {answer or '(No final response was produced.)'}")
        result = inspect_events(turn_events)
        pending_route = (
            decision.route if needs_specialist_followup(answer, result) else None
        )
        previous_route = decision.route
        previous_user_message = message
        previous_agent_response = answer
        print_inspection(result)
        report = write_report(answer, result, Path("artifacts/grounding_report.html"))
        print(f"HTML report: {report}\n")


def main() -> None:
    """Run the two-phase asynchronous terminal application."""
    asyncio.run(main_async())


if __name__ == "__main__":
    main()