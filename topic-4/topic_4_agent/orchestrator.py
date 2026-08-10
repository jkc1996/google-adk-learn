"""LLM-driven sub-agent orchestration pattern."""

from google.adk.agents import LlmAgent

from .config import MODEL_NAME


def create_orchestrator() -> LlmAgent:
    """Create an orchestrator that transfers control to one specialist."""
    planner = LlmAgent(
        name="orchestrated_planner",
        description="Creates outlines and implementation plans for project briefs.",
        model=MODEL_NAME,
        instruction="Create a concise outline for the user's requested project.",
        output_key="orchestrated_plan",
    )
    writer = LlmAgent(
        name="orchestrated_writer",
        description="Writes a new project brief from a user request.",
        model=MODEL_NAME,
        instruction=(
            "Write a concise project brief with Goal, Audience, Scope, and "
            "Success Measures."
        ),
        output_key="orchestrated_draft",
    )
    reviewer = LlmAgent(
        name="orchestrated_reviewer",
        description="Reviews a project brief supplied by the user.",
        model=MODEL_NAME,
        instruction="Review the supplied brief and return concise improvement advice.",
        output_key="orchestrated_review",
    )
    return LlmAgent(
        name="brief_orchestrator",
        description="Dynamically transfers each request to the right brief specialist.",
        model=MODEL_NAME,
        instruction=(
            "Transfer outline or planning requests to orchestrated_planner, new "
            "brief-writing requests to orchestrated_writer, and review requests "
            "to orchestrated_reviewer. Do not complete specialist work yourself."
        ),
        sub_agents=[planner, writer, reviewer],
        output_key="orchestrator_response",
    )