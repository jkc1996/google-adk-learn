"""Factory registry for Topic 5 node-based workflows."""

from collections.abc import Callable

from google.adk import Workflow

from .conditional import create_conditional_workflow
from .fixed import create_fixed_workflow
from .loop import create_loop_workflow
from .parallel import create_parallel_workflow


WORKFLOWS: dict[str, Callable[[], Workflow]] = {
    "fixed": create_fixed_workflow,
    "conditional": create_conditional_workflow,
    "parallel": create_parallel_workflow,
    "loop": create_loop_workflow,
}


def create_workflow(name: str) -> Workflow:
    try:
        return WORKFLOWS[name]()
    except KeyError as error:
        choices = ", ".join(WORKFLOWS)
        raise ValueError(f"Unknown workflow {name!r}. Choose one of: {choices}.") from error
