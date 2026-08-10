# Topic 3 — Grounding Tools and Isolated Specialists

## Purpose

Topic 3 explores how Gemini agents obtain current or source-backed external context. A tool-free classifier chooses one capability, then Python runs that specialist independently so incompatible tool categories never appear in the same model request.

## Learning objectives

- Use Google Search, Google Maps, and URL Context native grounding.
- Call Maps Grounding Lite MCP for place search, weather, and routes.
- Separate semantic routing from specialist execution.
- Inspect grounding queries, citations, Place IDs, and tool events.
- Preserve source attribution in an HTML report.
- Understand credentials, quotas, compatibility, and grounding limitations.

## Architecture

```text
User -> tool-free classifier -> validated RoutingDecision
                                  |
                                  v
                    Python creates one independent root
                     |       |       |        |
                   search   maps    URL      MCP
                     |       |       |        |
                     +---- response, events, metadata ----> HTML report
```

The router and specialist are separate model executions. The original message—not the router explanation—is sent to the specialist.

## Project structure

```text
topic-3/
|-- demo.py                    # two-phase terminal application
|-- topic_3_agent/
|   |-- agent.py               # router schema and specialist factories
|   |-- inspection.py          # grounding and MCP event inspection
|   `-- report.py              # safe HTML attribution report
|-- tests/
|-- requirements.txt
|-- .env.example
`-- pytest.ini
```

The generated `artifacts/` reports may contain prompt and model data.

## Prerequisites and setup

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r .\topic-3\requirements.txt
Set-Location .\topic-3
Copy-Item .env.example .env
```

Required for routing and native grounding:

```dotenv
GOOGLE_API_KEY=your-google-ai-studio-key
GOOGLE_GENAI_USE_VERTEXAI=FALSE
GOOGLE_MODEL=a-compatible-model-available-to-your-account
```

The code defaults to `gemini-2.5-flash`. Model availability and grounding support vary by account.

For Maps MCP, enable Maps Grounding Lite and configure:

```dotenv
GOOGLE_MAPS_API_KEY=your-google-maps-platform-key
```

Native Search, Maps, and URL grounding do not require this separate Maps key.

## How to run

```powershell
python demo.py
```

Use `/events` to show routing and specialist events and `/exit` to close the application. Successful turns write `artifacts/grounding_report.html`.

## Prompts and expected behavior

- `What changed in Google ADK this month? Cite sources.` — Search.
- `Suggest three museums in Pune using Maps sources.` — native Maps.
- `Summarize https://ai.google.dev/gemini-api/docs/google-search.` — URL Context; a complete URL overrides model routing.
- `What will the weather be in Pune tomorrow?` — Maps MCP.
- `Find a driving route from Pune Airport to Shaniwar Wada.` — Maps MCP.

Inspect citations, grounding metadata, MCP calls/responses, and the report. A short answer to a specialist follow-up continues that specialist so conversation context is retained.

## Key findings and limitations

- Native grounding tools are special model capabilities, not ordinary Python functions.
- Gemini tool combinations are restricted. Native grounding must not share a request with incompatible function declarations such as agent-transfer tools.
- A grounding sub-agent does not solve that restriction if delegation still declares both tool categories; two independent executions avoid it.
- Each grounding service has different metadata and attribution requirements.
- Native Maps focuses on places; structured weather and route lookup use Maps Grounding Lite MCP in this lab.
- Relative dates depend on reliable current-date context. The remote tool does not own the conversation clock.
- Weather lookup is not a complete forecasting system; range, coverage, and quality depend on the service.
- LLM routing can be wrong. Schemas, validation, URL override, clarification, and explicit failures provide the reliability boundary.
- All live capabilities depend on credentials, compatible models, network access, service enablement, and quota.

## Tests

```powershell
pytest
pytest -m live
```

Default tests are offline. The current specialist-compatibility test explicitly targets `gemini-2.5-flash`; if your local `.env` selects another model, run the offline suite with a test-only override:

```powershell
$env:GOOGLE_MODEL="gemini-2.5-flash"
pytest
```

Live tests can call Gemini or Maps and consume quota.

## Next topic

[Topic 4](../topic-4/README.md) removes external tools and compares fixed workflows, delegation, and orchestration patterns.

