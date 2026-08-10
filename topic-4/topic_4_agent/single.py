"""Single-agent execution pattern."""

from google.adk.agents import LlmAgent

from .config import MODEL_NAME


def create_single_agent() -> LlmAgent:
    """Create one agent that owns the complete project-brief task."""
    return LlmAgent(
        name="single_brief_agent",
        description="Creates a complete short project brief by itself.",
        model=MODEL_NAME,
        instruction=(
            "Create a concise project brief with Goal, Audience, Scope, and "
            "Success Measures. Complete the task yourself without delegation."
        ),
        output_key="single_brief",
    )