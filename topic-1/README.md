# Topic 1 — Agents and Function Tools

## Purpose

Topic 1 builds a store assistant that searches a local catalog and calculates order quotes. It introduces the boundary between an LLM agent, deterministic Python tools, structured tool results, and the final answer.

## Learning objectives

- Configure an ADK `LlmAgent` and expose a `root_agent`.
- Turn typed, documented Python functions into model-callable tools.
- Understand schemas derived from function names, docstrings, and type hints.
- Use `ToolContext` to update session state.
- Return stable success and recoverable error dictionaries.
- Distinguish function calls, tool responses, and final model responses.
- Store the final response with `output_key`.

## Architecture

```text
User -> store assistant -> search_catalog ---------+
                        -> calculate_order_quote --+-> structured result
                                                       |
                                                       v
                                                final answer + state
```

Gemini selects a tool. Python performs deterministic work and returns data; Gemini converts that data into the user-facing response.

## Project structure

```text
topic-1/
|-- run_demo.py                 # one-request runner and event display
|-- topic_1_agent/
|   |-- agent.py                # LlmAgent and root_agent
|   |-- tools.py                # catalog and quote tools
|   `-- eval_set_1.evalset.json # ADK evaluation set
|-- tests/                      # offline and live tests
|-- .env.example
`-- pytest.ini
```

## Prerequisites and setup

```powershell
.\.venv\Scripts\Activate.ps1
Set-Location .\topic-1
Copy-Item .env.example .env
```

Configure `topic-1/.env`:

```dotenv
GOOGLE_API_KEY=your-google-ai-studio-key
GOOGLE_GENAI_USE_VERTEXAI=FALSE
GOOGLE_MODEL=a-model-available-to-your-account
```

The code defaults to `gemini-2.5-flash` when `GOOGLE_MODEL` is omitted, but model access and quota vary by account.

## How to run

```powershell
python run_demo.py
python run_demo.py "Find audio products."
python run_demo.py "Quote 3 units of HD-300 with no discount."
adk run topic_1_agent
adk web .
```

The runner prints the request, selected tool and arguments, tool response, final answer, and in-memory state.

## Prompts and expected behavior

- `Find products related to keyboards.` — catalog search.
- `Quote 2 units of KB-100 with discount LEARN10.` — direct quote.
- `Quote 3 Wireless Mice with no discount.` — search and quote.
- `Quote zero units of KB-100.` — invalid-quantity result.
- `Quote one unit of XX-999.` — unknown-product result.
- `Hello. What can you do?` — no tool required.

Inspect `catalog_search_count`, `last_successful_quote`, and `last_agent_response` in the printed state.

## Key findings and limitations

- Tool selection is LLM-driven and not mathematically deterministic.
- Clear names, docstrings, type hints, and instructions improve tool use.
- Recoverable business errors should be structured so the agent can recover.
- Unexpected programming failures should not be disguised as business results.
- The catalog is local and static; there is no external API or database.
- `output_key` stores the final LLM answer, not the intermediate tool result.

## Tests

```powershell
pytest
pytest -m live
```

The default suite is offline. Live tests require a key and consume quota.

## Next topic

[Topic 2](../topic-2/README.md) persists complete chat threads and explores Runner, Session, Event, and SQLite storage.
