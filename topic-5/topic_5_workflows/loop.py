"""A bounded dynamic writer/reviewer workflow."""

from collections.abc import Callable
from typing import Any

from google.adk import Context, Workflow
from google.adk.workflow import START, node

from .config import MAX_REVISIONS
from .models import BriefDraft, LoopWriterInput, ReviewDecision
from .nodes import reviewer_node, writer_node


def revision_cycle(
    request: str,
    write: Callable[[LoopWriterInput], BriefDraft],
    review: Callable[[BriefDraft], ReviewDecision],
    max_iterations: int = MAX_REVISIONS,
) -> tuple[BriefDraft, ReviewDecision, int]:
    """Pure bounded-loop helper used by offline tests and the dynamic node."""
    draft = BriefDraft(brief="")
    decision = ReviewDecision(approved=False, feedback="Create the first draft.")
    for iteration in range(1, max_iterations + 1):
        draft = write(LoopWriterInput(
            request=request,
            previous_draft=draft.brief,
            feedback=decision.feedback,
            iteration=iteration,
        ))
        decision = review(draft)
        if decision.approved:
            return draft, decision, iteration
    return draft, decision, max_iterations


def create_loop_workflow() -> Workflow:
    writer = writer_node("loop_writer")
    reviewer = reviewer_node("loop_reviewer")

    @node(name="revision_controller", rerun_on_resume=True)
    async def revision_controller(ctx: Context, node_input: str) -> dict[str, Any]:
        draft = BriefDraft(brief="")
        decision = ReviewDecision(approved=False, feedback="Create the first draft.")
        for iteration in range(1, MAX_REVISIONS + 1):
            writer_input = LoopWriterInput(
                request=node_input,
                previous_draft=draft.brief,
                feedback=decision.feedback,
                iteration=iteration,
            )
            draft_result = await ctx.run_node(
                writer, writer_input, run_id=f"write-{iteration}"
            )
            draft = BriefDraft.model_validate(draft_result)
            review_result = await ctx.run_node(
                reviewer, draft, run_id=f"review-{iteration}"
            )
            decision = ReviewDecision.model_validate(review_result)
            if decision.approved:
                break
        return {
            "brief": draft.brief,
            "approved": decision.approved,
            "feedback": decision.feedback,
            "iterations": iteration,
        }

    return Workflow(
        name="loop_brief_workflow",
        description="Dynamically revises a brief for at most three iterations.",
        edges=[(START, revision_controller)],
    )
