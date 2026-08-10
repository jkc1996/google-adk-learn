"""A graph whose deterministic node selects one branch."""

from google.adk import Context, Workflow
from google.adk.events import Event
from google.adk.workflow import START, node

from .nodes import classify_route_text, reviewer_node, writer_node


def create_conditional_workflow() -> Workflow:
    @node(name="request_classifier")
    def classify(ctx: Context, node_input: str) -> Event:
        route = classify_route_text(node_input)
        ctx.route = route
        return Event(output=node_input)

    create = writer_node("conditional_writer")
    review = reviewer_node("conditional_reviewer", final=True)
    return Workflow(
        name="conditional_brief_workflow",
        description="Routes create and review commands to different nodes.",
        edges=[
            (START, classify),
            (classify, {"create": create, "review": review}),
        ],
    )
