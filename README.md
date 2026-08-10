# Google ADK Learning Lab

This repository is a progressive, hands-on exploration of Google Agent
Development Kit (ADK). Each topic is a small runnable project focused on one
group of concepts, with offline tests and optional live Gemini tests.

The examples favor visible execution, small architectures, and learning over
production concerns such as deployment, distributed workers, monitoring, and
full reliability engineering.

## Prerequisites

- Python 3.10 or newer (`google-adk` 2.6.2 requires Python 3.10+).
- PowerShell and a Python virtual environment.
- A [Google AI Studio](https://aistudio.google.com/app/apikey) API key for live
  agent runs.
- For Topic 3 Maps MCP only: a Google Maps Platform key with Maps Grounding
  Lite enabled.

## Common setup

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r .\requirements.txt
```

Each topic may have additional dependencies. Install its own
`requirements.txt` where provided, copy `.env.example` to `.env`, and add your
credentials there. Model access varies by account, so `GOOGLE_MODEL` is
configurable in every example.

## Topics

| Topic | Main concepts | Example | Primary command | Requirements |
|---|---|---|---|---|
| [Topic 1](topic-1/README.md) | `LlmAgent`, function tools, `ToolContext`, structured results, `output_key` | Store assistant | `python run_demo.py` | Gemini API key |
| [Topic 2](topic-2/README.md) | Runner, events, persistent sessions, SQLite | Persistent math chat | `python chat.py` | Gemini API key; DB extras |
| [Topic 3](topic-3/README.md) | Search, Maps and URL grounding; Maps MCP; isolated specialists | Grounding router | `python demo.py` | Gemini key; optional Maps key |
| [Topic 4](topic-4/README.md) | Single, sequential, parallel, loop, AgentTool, orchestration | Execution-pattern lab | `python demo.py single` | Gemini API key |
| [Topic 5](topic-5/README.md) | Graph nodes, edges, routes, joins, dynamic workflows | Node-workflow lab | `python demo.py fixed` | Gemini API key; ADK 2.6.2 |

## Recommended learning order

1. Start with one agent and typed Python tools in Topic 1.
2. Learn how Runner executions become persistent sessions and events in Topic 2.
3. Add reliable external context and study grounding restrictions in Topic 3.
4. Compare classic multi-agent execution patterns in Topic 4.
5. Rebuild fixed, conditional, parallel, and loop control with the newer
   node-based `Workflow` API in Topic 5.

See [docs/detailed-topic.md](docs/detailed-topic.md) for the compact curriculum.

## Tests and API quota

Run tests from the relevant topic directory:

```powershell
pytest
```

The default suite excludes tests marked `live`, so it does not call Gemini or
Maps APIs. Live tests require configured credentials and consume quota:

```powershell
pytest -m live
```

## Credentials and generated data

- Never commit `.env` files or real API keys.
- Use `.env.example` only as a template.
- Topic 2 generates a local SQLite database containing conversation history.
- Topic 3 generates HTML grounding reports that can contain user prompts and
  model output.
- Treat local databases, reports, and event logs as potentially sensitive.

## Scope

These are educational proofs of concept, not production reference
architectures. Before production use, add authentication, authorization,
observability, evaluation, retry policy, secret management, data retention,
cost controls, and deployment-specific safeguards.
