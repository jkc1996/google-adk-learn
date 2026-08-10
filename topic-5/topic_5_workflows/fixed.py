"""A static, fixed-order graph workflow."""

from google.adk import Workflow
from google.adk.workflow import START

from .nodes import planner_node, reviewer_node, writer_node


def create_fixed_workflow() -> Workflow:
    planner = planner_node("fixed_planner")
    writer = writer_node("fixed_writer")
    reviewer = reviewer_node("fixed_reviewer", final=True)
    return Workflow(
        name="fixed_brief_workflow",
        description="Runs planning, writing, and review in a fixed order.",
        edges=[(START, planner, writer, reviewer)],
    )
