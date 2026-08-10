# Google ADK Learning Topics

## Topic 1 — Agent and Function Tool Development

Configure an `LlmAgent`, build typed Python tools, use `ToolContext`, return structured errors, distinguish tool results from final responses, and store output in state. See [Topic 1](../topic-1/README.md).

## Topic 2 — Persistent Sessions, Runner, and Events

Treat one ADK session as one chat thread, persist it with SQLite, resume conversations, and inspect function and response events. See [Topic 2](../topic-2/README.md).

## Topic 3 — Grounding Tools and Isolated Specialists

Explore Search, Maps, URL Context, and Maps Grounding Lite MCP. Use a tool-free classifier followed by an independent specialist execution to respect grounding tool-combination restrictions and preserve attribution metadata. See [Topic 3](../topic-3/README.md).

## Topic 4 — Agent Execution Patterns

Compare single, sequential, parallel, loop, AgentTool, and orchestrated execution. Study state-based exchange and conversation ownership. Template workflow classes remain for learning but are deprecated in ADK 2.6.2. See [Topic 4](../topic-4/README.md).

## Topic 5 — Node-Based and Dynamic Workflows

Use the newer `Workflow` API for fixed graphs, conditional routes, parallel fan-out/join, and bounded dynamic loops. Compare direct edge outputs with Topic 4's `output_key` state exchange. See [Topic 5](../topic-5/README.md).
