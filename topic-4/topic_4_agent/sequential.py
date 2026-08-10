"""Sequential planner, writer, and reviewer workflow."""

from google.adk.agents import LlmAgent, SequentialAgent

from .config import MODEL_NAME


def create_sequential_workflow() -> SequentialAgent:
    """Create a deterministic planner -> writer -> reviewer pipeline."""
    planner = LlmAgent(
        name="sequential_planner",
        description="Creates the outline for a project brief.",
        model=MODEL_NAME,
        instruction="Create a compact outline for the requested project brief.",
        output_key="brief_plan",
    )
    writer = LlmAgent(
        name="sequential_writer",
        description="Writes a project brief from an existing outline.",
        model=MODEL_NAME,
        instruction=(
            "Write the project brief from this planner output:\n{brief_plan}\n"
            "Use Goal, Audience, Scope, and Success Measures headings."
        ),
        output_key="brief_draft",
    )
    reviewer = LlmAgent(
        name="sequential_reviewer",
        description="Reviews and returns the final concise brief.",
        model=MODEL_NAME,
        instruction=(
            "Review this draft for clarity and completeness, then return the "
            "improved final brief only:\n{brief_draft}"
        ),
        output_key="final_brief",
    )
    return SequentialAgent(
        name="sequential_brief_workflow",
        description="Runs planning, writing, and review in a fixed order.",
        sub_agents=[planner, writer, reviewer],
    )