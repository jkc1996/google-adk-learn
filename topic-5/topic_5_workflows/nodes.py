"""Reusable LLM nodes and deterministic routing helpers."""

from google.adk.agents import LlmAgent

from .config import MODEL_NAME
from .models import Analysis, BriefDraft, BriefPlan, FinalBrief, ReviewDecision


def classify_route_text(request: str) -> str:
    """Choose a deterministic learning route from an explicit command."""
    normalized = request.strip().lower()
    if normalized.startswith("review:"):
        return "review"
    if normalized.startswith("create:") or normalized:
        return "create"
    raise ValueError("The workflow request cannot be empty.")


def planner_node(name: str = "planner") -> LlmAgent:
    return LlmAgent(
        name=name,
        model=MODEL_NAME,
        mode="task",
        instruction=(
            "Create a compact project-brief plan from the node input. Return "
            "only the requested structured fields."
        ),
        output_schema=BriefPlan,
    )


def writer_node(name: str = "writer") -> LlmAgent:
    return LlmAgent(
        name=name,
        model=MODEL_NAME,
        mode="task",
        instruction=(
            "Write a concise project brief from the node input. Include Goal, "
            "Audience, Scope, Benefits, Risks, and Open Questions."
        ),
        output_schema=BriefDraft,
    )


def reviewer_node(name: str = "reviewer", final: bool = False) -> LlmAgent:
    return LlmAgent(
        name=name,
        model=MODEL_NAME,
        mode="task",
        instruction=(
            "Review the supplied brief for clarity and completeness. "
            + (
                "Return an improved final brief and a short review summary."
                if final
                else "Approve only if it contains Goal, Audience, Scope, Benefits, Risks, and Open Questions; otherwise give actionable feedback."
            )
        ),
        output_schema=FinalBrief if final else ReviewDecision,
    )


def analysis_node(name: str, focus: str) -> LlmAgent:
    return LlmAgent(
        name=name,
        model=MODEL_NAME,
        mode="task",
        instruction=f"Analyze only the {focus} of the requested project. Return concise points.",
        output_schema=Analysis,
    )
