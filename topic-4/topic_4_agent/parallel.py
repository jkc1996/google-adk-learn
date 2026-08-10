"""Parallel analysis followed by deterministic synthesis."""

from google.adk.agents import LlmAgent, ParallelAgent, SequentialAgent

from .config import MODEL_NAME


def create_parallel_workflow() -> SequentialAgent:
    """Create three independent analyses followed by one synthesis step."""
    benefits = LlmAgent(
        name="benefits_analyst",
        description="Identifies expected benefits independently.",
        model=MODEL_NAME,
        instruction="List the three most important benefits for the requested project.",
        output_key="benefits_analysis",
    )
    risks = LlmAgent(
        name="risks_analyst",
        description="Identifies project risks independently.",
        model=MODEL_NAME,
        instruction="List the three most important risks for the requested project.",
        output_key="risks_analysis",
    )
    questions = LlmAgent(
        name="questions_analyst",
        description="Identifies unresolved questions independently.",
        model=MODEL_NAME,
        instruction="List three questions that must be answered before implementation.",
        output_key="questions_analysis",
    )
    analysis = ParallelAgent(
        name="parallel_brief_analysis",
        description="Runs benefits, risks, and questions analysis concurrently.",
        sub_agents=[benefits, risks, questions],
    )
    synthesis = LlmAgent(
        name="parallel_synthesizer",
        description="Combines independent analyses into one brief.",
        model=MODEL_NAME,
        instruction=(
            "Create a concise project brief using these independent results.\n"
            "Benefits:\n{benefits_analysis}\nRisks:\n{risks_analysis}\n"
            "Open questions:\n{questions_analysis}"
        ),
        output_key="parallel_brief",
    )
    return SequentialAgent(
        name="parallel_then_synthesize_workflow",
        description="Runs independent analysis concurrently, then synthesizes it.",
        sub_agents=[analysis, synthesis],
    )