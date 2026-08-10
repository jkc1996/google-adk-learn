"""Run one request while displaying the agent/tool response boundary."""

import argparse
import asyncio
import json
from typing import Any

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from topic_1_agent import root_agent


APP_NAME = "topic_1_store_demo"
USER_ID = "learning_user"
SESSION_ID = "topic_1_session"


def _json(value: Any) -> str:
    """Serialize ADK/Python values into readable demonstration output."""
    if hasattr(value, "model_dump"):
        value = value.model_dump(exclude_none=True)
    return json.dumps(value, indent=2, default=str)


async def run_request(prompt: str) -> None:
    """Run one prompt and print tool calls, tool results, and final response.

    Args:
        prompt: Natural-language request to send to the store assistant.

    Returns:
        None. The function prints the educational execution trace and the final
        in-memory session state to standard output.
    """
    session_service = InMemorySessionService()
    await session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
    )
    runner = Runner(
        app_name=APP_NAME,
        agent=root_agent,
        session_service=session_service,
    )
    message = types.Content(role="user", parts=[types.Part(text=prompt)])

    print(f"USER REQUEST\n{prompt}\n")
    final_response = ""
    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=SESSION_ID,
        new_message=message,
    ):
        for function_call in event.get_function_calls():
            print(f"TOOL SELECTED: {function_call.name}")
            print(f"TOOL INPUT\n{_json(function_call.args)}\n")

        for function_response in event.get_function_responses():
            print(f"TOOL RESPONSE: {function_response.name}")
            print(f"{_json(function_response.response)}\n")

        if event.is_final_response() and event.content:
            final_response = "".join(
                part.text or "" for part in (event.content.parts or [])
            )

    print(f"AGENT FINAL RESPONSE\n{final_response}\n")
    session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=SESSION_ID,
    )
    state = dict(session.state) if session else {}
    print(f"SESSION STATE\n{_json(state)}")
    print(
        "\nNotice: tool responses are structured dictionaries, while "
        "last_agent_response is the final natural-language answer saved by "
        "the agent's output_key."
    )


def main() -> None:
    """Parse the optional prompt and execute the asynchronous demonstration."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "prompt",
        nargs="?",
        default="Quote 2 Mechanical Keyboards with discount code LEARN10.",
        help="Request to send to the store assistant.",
    )
    args = parser.parse_args()
    asyncio.run(run_request(args.prompt))


if __name__ == "__main__":
    main()

