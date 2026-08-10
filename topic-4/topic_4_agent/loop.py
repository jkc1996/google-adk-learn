"""Bounded writer-reviewer refinement loop."""

from google.adk.agents import LlmAgent, LoopAgent
from google.adk.tools import exit_loop

from .config import MODEL_NAME


def create_loop_workflow() -> LoopAgent:
    """Create a writer-reviewer loop capped at three iterations."""
    writer = LlmAgent(
        name="loop_writer",
        description="Creates or revises the project brief.",
        model=MODEL_NAME,
        instruction=(
            "Write or improve a concise project brief.\n"
            "Existing draft, if any:\n{loop_draft?}\n"
            "Reviewer feedback, if any:\n{loop_feedback?}\n"
            "Include Goal, Audience, Scope, and Success Measures."
        ),
        output_key="loop_draft",
    )
    reviewer = LlmAgent(
        name="loop_reviewer",
        description="Checks the draft and either exits or requests one revision.",
        model=MODEL_NAME,
        instruction=(
            "Review this draft:\n{loop_draft}\n"
            "If it has clear Goal, Audience, Scope, and Success Measures, call "
            "exit_loop. Otherwise return short, actionable revision feedback."
        ),
        tools=[exit_loop],
        output_key="loop_feedback",
    )
    return LoopAgent(
        name="brief_refinement_loop",
        description="Repeats writing and review until accepted or capped.",
        sub_agents=[writer, reviewer],
        max_iterations=3,
    )