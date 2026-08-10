"""Persistent terminal chat built with ADK Runner and DatabaseSessionService."""

import asyncio
from datetime import datetime

from google.adk.runners import Runner
from google.adk.sessions import BaseSessionService, Session
from google.genai import types

from topic_2_agent import root_agent
from topic_2_agent.events import chat_messages, event_text, print_event_timeline, print_transcript
from topic_2_agent.sessions import (
    APP_NAME,
    USER_ID,
    close_session_service,
    create_chat_session,
    create_session_service,
    get_chat_session,
    list_chat_sessions,
)


def parse_menu_selection(value: str, session_count: int) -> int | str | None:
    """Validate a session-menu choice without performing any I/O.

    Args:
        value: Raw text entered by the user.
        session_count: Number of numbered existing sessions in the menu.

    Returns:
        Zero-based session index, ``"new"``, ``"quit"``, or ``None`` for an
        invalid selection.
    """
    normalized = value.strip().lower()
    if normalized == "n":
        return "new"
    if normalized == "q":
        return "quit"
    if normalized.isdigit():
        index = int(normalized) - 1
        if 0 <= index < session_count:
            return index
    return None


def message_count(session: Session) -> int:
    """Return the number of user and final assistant messages in a session."""
    return len(chat_messages(session.events))


def print_session_menu(sessions: list[Session]) -> None:
    """Display persisted chat threads in most-recently-updated order."""
    print("\nPersistent ADK Chats\n")
    if sessions:
        print("Existing chat threads:\n")
        for index, session in enumerate(sessions, start=1):
            updated = datetime.fromtimestamp(session.last_update_time).strftime(
                "%Y-%m-%d %H:%M"
            )
            print(
                f"{index}. {session.id}  Updated: {updated}  "
                f"Messages: {message_count(session)}"
            )
    else:
        print("No existing chat threads were found.")
    print("\nN. Create a new chat")
    print("Q. Quit")


async def select_session(service: BaseSessionService) -> Session | None:
    """Let the user open a persisted session or create an independent one."""
    sessions = await list_chat_sessions(service)
    while True:
        print_session_menu(sessions)
        try:
            raw_selection = input("\nSelect a chat: ")
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        selection = parse_menu_selection(raw_selection, len(sessions))
        if selection == "quit":
            return None
        if selection == "new":
            session = await create_chat_session(service)
            print(f"\nCreated new chat: {session.id}")
            return session
        if isinstance(selection, int):
            # Re-read after selection so the conversation is as current as the
            # database, rather than relying on the menu's earlier snapshot.
            session = await get_chat_session(service, sessions[selection].id)
            if session is None:
                print("That chat no longer exists. Restarting the menu.")
                sessions = await list_chat_sessions(service)
                continue
            return session
        print("Invalid selection. Enter a listed number, N, or Q.")


async def run_turn(
    runner: Runner,
    *,
    session_id: str,
    text: str,
) -> str:
    """Execute one user turn against the selected persistent chat thread.

    Args:
        runner: ADK runner connected to the same persistent session service.
        session_id: Existing session whose history becomes model context.
        text: Non-empty user message.

    Returns:
        Final user-facing response text. An empty string means the invocation
        completed without yielding a textual final response.
    """
    message = types.Content(role="user", parts=[types.Part(text=text)])
    final_response = ""
    async for event in runner.run_async(
        user_id=USER_ID,
        session_id=session_id,
        new_message=message,
    ):
        if event.is_final_response():
            final_response = event_text(event).strip()
    return final_response


async def chat_loop(service: BaseSessionService, session: Session) -> None:
    """Display old history and continue one selected session interactively."""
    print("\n--- Previous conversation ---\n")
    print_transcript(session.events)
    print("--- Continue conversation ---")
    print("Commands: /events shows stored events; /exit closes the program.\n")
    runner = Runner(
        app_name=APP_NAME,
        agent=root_agent,
        session_service=service,
    )
    while True:
        try:
            raw_message = input("You: ")
        except (EOFError, KeyboardInterrupt):
            print("\nClosing chat. All completed turns remain persisted.")
            return
        message = raw_message.strip()
        if not message:
            print("Please enter a message, /events, or /exit.")
            continue
        if message.lower() == "/exit":
            print("Closing chat. All completed turns remain persisted.")
            return
        if message.lower() == "/events":
            refreshed = await get_chat_session(service, session.id)
            if refreshed is None:
                print("The selected session could not be retrieved.")
                return
            print_event_timeline(refreshed.events)
            continue
        try:
            response = await run_turn(runner, session_id=session.id, text=message)
        except Exception as error:  # Keep an API failure from destroying the UI.
            print(f"Agent error: {error}")
            continue
        print(f"Agent: {response or '(No final text response was produced.)'}\n")


async def main_async() -> None:
    """Open persistent storage, select one chat, and close cleanly on exit."""
    service = create_session_service()
    try:
        session = await select_session(service)
        if session is not None:
            await chat_loop(service, session)
    finally:
        await close_session_service(service)


def main() -> None:
    """Run the asynchronous persistent chat application."""
    try:
        asyncio.run(main_async())
    except KeyboardInterrupt:
        print("\nChat closed. Persisted sessions were not deleted.")


if __name__ == "__main__":
    main()

