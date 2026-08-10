"""Factory registry for all Topic 4 execution patterns."""

from collections.abc import Callable

from google.adk.agents import BaseAgent

from .agent_tool_pattern import create_agent_tool_workflow
from .loop import create_loop_workflow
from .orchestrator import create_orchestrator
from .parallel import create_parallel_workflow
from .sequential import create_sequential_workflow
from .single import create_single_agent


PATTERNS: dict[str, Callable[[], BaseAgent]] = {
    "single": create_single_agent,
    "sequential": create_sequential_workflow,
    "parallel": create_parallel_workflow,
    "loop": create_loop_workflow,
    "agent-tool": create_agent_tool_workflow,
    "orchestrator": create_orchestrator,
}


def create_pattern(name: str) -> BaseAgent:
    """Create a fresh root agent for one known execution pattern."""
    try:
        factory = PATTERNS[name]
    except KeyError as error:
        choices = ", ".join(PATTERNS)
        raise ValueError(f"Unknown pattern {name!r}. Choose one of: {choices}.") from error
    return factory()