"""A fan-out, join, and synthesis graph workflow."""

from google.adk import Workflow
from google.adk.agents import LlmAgent
from google.adk.workflow import START, JoinNode

from .config import MODEL_NAME
from .models import FinalBrief
from .nodes import analysis_node


def create_parallel_workflow() -> Workflow:
    benefits = analysis_node("benefits_analyst", "benefits")
    risks = analysis_node("risks_analyst", "risks")
    questions = analysis_node("questions_analyst", "open questions")
    joined = JoinNode(name="analysis_join")
    synthesis = LlmAgent(
        name="parallel_synthesizer",
        model=MODEL_NAME,
        mode="task",
        instruction=(
            "Synthesize the joined benefits, risks, and open questions into a "
            "short project brief. Preserve meaningful points from every branch."
        ),
        output_schema=FinalBrief,
    )
    return Workflow(
        name="parallel_brief_workflow",
        description="Runs three independent analyses before joining them.",
        edges=[
            (START, (benefits, risks, questions)),
            ((benefits, risks, questions), joined),
            (joined, synthesis),
        ],
        max_concurrency=3,
    )
