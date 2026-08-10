# Topic 5 — Node-Based Workflows

## Purpose

Topic 5 explores ADK 2.6.2's newer `Workflow` API. It rebuilds fixed, conditional, parallel, and loop patterns as graphs and dynamic nodes using the project-brief scenario from Topic 4.

## Learning objectives

- Define workflows with nodes, edges, and `START`.
- Pass outputs directly over graph edges.
- Select labeled edges with `ctx.route`.
- Aggregate concurrent nodes with `JoinNode`.
- Use `Context.run_node()` in a dynamic Python controller.
- Bound iteration with structured decisions and a hard limit.
- Compare graph data flow with session-state placeholders.

## Architecture

```text
Fixed:       START -> planner -> writer -> reviewer
Conditional: START -> classifier --create--> writer
                                  `-review--> reviewer
Parallel:    START -> three analysts -> JoinNode -> synthesizer
Loop:        START -> controller -> writer <-> reviewer (maximum 3)
```

## Project structure

```text
topic-5/
|-- demo.py                         # workflow CLI and timeline
|-- topic_5_workflows/
|   |-- registry.py                 # workflow factory registry
|   |-- nodes.py / models.py        # reusable nodes and schemas
|   |-- fixed.py / conditional.py / parallel.py / loop.py
|   `-- agent.py                    # default root workflow
|-- tests/
|-- requirements.txt
|-- .env.example
`-- pytest.ini
```

## Prerequisites and setup

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -r .\topic-5\requirements.txt
Set-Location .\topic-5
Copy-Item .env.example .env
```

Configure `GOOGLE_API_KEY` and a `GOOGLE_MODEL` available to your account. The code default is `gemini-2.5-flash`; availability varies.

## How to run

```powershell
python demo.py fixed
python demo.py conditional
python demo.py parallel
python demo.py loop
python demo.py fixed Create a brief for an HR assistant
python demo.py conditional create: Create a brief for an HR assistant
python demo.py conditional review: Goal: Build an internal policy assistant. Audience: Employees.
```

Conditional routing uses `create:` and `review:` prefixes to teach deterministic graph routing. A review command must include the actual brief text.

## Prompts and expected behavior

- Fixed — planner output flows to writer, then reviewer.
- Conditional `create:` — only the writer branch runs.
- Conditional `review:` — only the reviewer branch runs.
- Parallel — three analysts complete before synthesis.
- Loop — writer and reviewer repeat until approval or iteration three.

Parallel edges:

```python
edges=[
    (START, (benefits, risks, questions)),
    ((benefits, risks, questions), joined),
    (joined, synthesis),
]
```

The first edge fans out the input. `JoinNode` waits for every predecessor and aggregates their outputs. The final edge supplies that aggregate directly as the synthesizer's node input.

## Key findings and limitations

- Edges carry outputs directly; a basic chain does not need `output_key` or placeholders.
- `output_key` remains an `LlmAgent` state feature, but it is not Workflow's primary transfer mechanism.
- State remains useful outside direct edge flow or across turns.
- `JoinNode` prevents synthesis from running once per branch.
- Route values must match declared labels; explicit rules should be deterministic.
- Dynamic Python control means the application owns loop bounds and decisions.
- Parallel execution reduces elapsed time only when branches are independent and does not reduce call count.
- `Workflow` is the root abstraction in this lab and cannot currently be an `LlmAgent` sub-agent.

## Tests

```powershell
pytest
pytest -m live
```

Default tests are offline. Four live tests are excluded by default and consume Gemini quota when enabled.

## Next topic

Topic 5 completes the current sequence. Follow-up study could cover workflow persistence and resume, human input, retries, evaluation, deployment, and distributed execution.
