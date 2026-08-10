# Topic 2 — Persistent Sessions, Runner, and Events

## Purpose

Topic 2 builds a persistent terminal math chat. It demonstrates how one ADK session represents one conversation thread and how SQLite allows that thread to continue after the Python process exits.

## Learning objectives

- Execute an agent with `Runner.run_async`.
- Create, list, load, and continue ADK sessions.
- Use `DatabaseSessionService` with SQLite.
- Distinguish current Runner events from stored `Session.events`.
- Inspect function calls, function responses, final responses, and errors.
- Keep separate chat histories isolated by session ID.

## Architecture

```text
chat.py -> DatabaseSessionService -> data/session.db
   |
   +-> choose/create session -> Runner -> math agent -> calculator
                                      |
                                      +-> events persisted to same session
```

The central rule is: **one ADK Session equals one chat thread**.

## Project structure

```text
topic-2/
|-- chat.py                    # session menu and terminal chat
|-- topic_2_agent/
|   |-- agent.py               # math LlmAgent
|   |-- tools.py               # deterministic calculator
|   |-- sessions.py            # SQLite session helpers
|   `-- events.py              # transcript and event rendering
|-- tests/
|-- requirements.txt
|-- .env.example
`-- pytest.ini
```

`data/session.db` is generated at runtime and is not source code.

## Prerequisites and setup

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r .\topic-2\requirements.txt
Set-Location .\topic-2
Copy-Item .env.example .env
```

Configure `topic-2/.env` with `GOOGLE_API_KEY`, `GOOGLE_GENAI_USE_VERTEXAI=FALSE`, and a `GOOGLE_MODEL` available to your account. The code default is `gemini-2.5-flash`.

## How to run

```powershell
python chat.py
```

Choose `N` to create a thread, a number to reopen a stored thread, or `Q` to quit. Inside a chat:

| Input | Behavior |
|---|---|
| Normal text | Runs and persists one turn |
| `/events` | Displays the stored event timeline |
| `/exit` | Closes without deleting data |
| Empty text | Rejected without a model call |

## Prompts and expected behavior

- `What is 25 multiplied by 8?`
- `Divide 144 by 12.`
- `Divide 10 by zero.` — structured tool error.
- `What is 7 raised to the power of 3?` — unsupported operation explanation.

Exit and restart `chat.py` to prove persistence. Reopen the old session and ask a follow-up. Inspect `data/session.db` with a SQLite client only after it has been generated; avoid editing it while the application is running.

## Key findings and limitations

- A session ID controls conversation continuity and isolation.
- Runner events describe the current invocation; stored session events describe the complete thread.
- Persistence stores model and user content, so the database may contain sensitive data.
- SQLite is appropriate for this local learning example, not automatically for concurrent production workloads.
- The calculator is intentionally limited to add, subtract, multiply, and divide.

## Tests

```powershell
pytest
pytest -m live
```

Default tests are offline. Live tests require a key and consume quota.

## Next topic

[Topic 3](../topic-3/README.md) adds external information through native grounding and Maps MCP while preserving inspectable events and attribution.
