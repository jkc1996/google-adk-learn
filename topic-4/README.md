# Topic 4 — Agent Execution Patterns

## Purpose

Topic 4 compares six ADK execution patterns using one scenario: creating and improving a project brief. It focuses on order, control ownership, information exchange, events, latency, and model-call cost.

## Learning objectives

- Compare single, sequential, parallel, loop, AgentTool, and orchestrator execution.
- Exchange data through `output_key` and session state.
- Understand AgentTool return control and sub-agent transfer ownership.
- Inspect authors, calls, transfers, output, and state.
- Choose patterns based on dependencies, concurrency, refinement, and routing.

## Architecture

```text
User prompt -> selected pattern -> one or more brief agents
                                      |
                                      +-> events + final brief + state
```

Sequential, parallel, and loop use ADK's older template agents. AgentTool and orchestrator demonstrate two forms of delegation.

## Project structure

```text
topic-4/
|-- demo.py                       # pattern CLI and timeline
|-- topic_4_agent/
|   |-- registry.py               # factory registry
|   |-- single.py / sequential.py / parallel.py / loop.py
|   |-- agent_tool_pattern.py     # specialist as tool
|   `-- orchestrator.py           # sub-agent transfer
|-- tests/
|-- requirements.txt
|-- .env.example
`-- pytest.ini
```

## Prerequisites and setup

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r .\topic-4\requirements.txt
Set-Location .\topic-4
Copy-Item .env.example .env
```

Set `GOOGLE_API_KEY`, `GOOGLE_GENAI_USE_VERTEXAI=FALSE`, and a `GOOGLE_MODEL` available to your account. Model names are configurable because availability changes.

## How to run

```powershell
python demo.py single
python demo.py sequential
python demo.py parallel
python demo.py loop
python demo.py agent-tool
python demo.py orchestrator
python demo.py sequential Create a brief for an internal support chatbot
```

The CLI prints events, authors, function activity, transfers, final output, and session state.

## Prompts and expected behavior

- `Create a brief for an internal policy assistant.`
- `Plan a project brief for an employee support chatbot.`
- `Review this brief and identify missing risks.`

Use the same prompt across patterns. Compare executed agents, concurrency, calls, and intermediate data.

| Pattern | Control | Information exchange | Best fit |
|---|---|---|---|
| Single | One LLM | Direct response | Small cohesive task |
| Sequential | Fixed order | `output_key` and placeholders | Dependent stages |
| Parallel | Concurrent branches then synthesis | Separate state keys | Independent analyses |
| Loop | Repeated writer/reviewer | Draft and feedback state | Bounded refinement |
| AgentTool | Parent calls specialist | Tool return value | Reusable specialist |
| Orchestrator | LLM selects and transfers | Invocation context | Dynamic ownership routing |

## Key findings and limitations

- `output_key` writes an agent result to state; `{placeholder}` reads it later.
- Parallel branches need unique keys and an aggregation step.
- AgentTool returns to the coordinator; transfer makes the child own the response.
- LLM routing and tool selection are probabilistic and require evaluation.
- Parallelism can reduce elapsed latency but not total model calls.
- Loops require an exit condition and hard iteration limit.
- `SequentialAgent`, `ParallelAgent`, and `LoopAgent` are deprecated in ADK 2.6.2. They remain for learning; Topic 5 uses the newer `Workflow` API.

## Tests

```powershell
pytest
pytest -m live
```

Default tests are offline. Live patterns may use several calls and consume substantial quota.

## Next topic

[Topic 5](../topic-5/README.md) expresses these patterns with nodes, edges, joins, and dynamic workflows.
