"""Offline structural tests for node-based workflows."""
from google.adk import Workflow
from google.adk.agents import LlmAgent
from google.adk.workflow import FunctionNode, JoinNode
from topic_5_workflows.config import MAX_REVISIONS, MODEL_NAME
from topic_5_workflows.loop import revision_cycle
from topic_5_workflows.models import BriefDraft, LoopWriterInput, ReviewDecision
from topic_5_workflows.nodes import classify_route_text
from topic_5_workflows.registry import WORKFLOWS, create_workflow

def nodes(workflow):
    return {item.name: item for item in workflow.graph.nodes}

def edges(workflow):
    return {(edge.from_node.name, edge.to_node.name, edge.route) for edge in workflow.graph.edges}

def test_registry_builds_four_workflows():
    assert list(WORKFLOWS) == ["fixed", "conditional", "parallel", "loop"]
    assert all(isinstance(create_workflow(name), Workflow) for name in WORKFLOWS)

def test_fixed_graph_order():
    graph_edges = edges(create_workflow("fixed"))
    assert ("fixed_planner", "fixed_writer", None) in graph_edges
    assert ("fixed_writer", "fixed_reviewer", None) in graph_edges

def test_conditional_routes():
    workflow = create_workflow("conditional")
    assert isinstance(nodes(workflow)["request_classifier"], FunctionNode)
    assert ("request_classifier", "conditional_writer", "create") in edges(workflow)
    assert ("request_classifier", "conditional_reviewer", "review") in edges(workflow)
    assert classify_route_text("create: new") == "create"
    assert classify_route_text("review: existing") == "review"

def test_parallel_fan_out_and_join():
    workflow = create_workflow("parallel")
    assert workflow.max_concurrency == 3
    assert isinstance(nodes(workflow)["analysis_join"], JoinNode)
    predecessors = {edge.from_node.name for edge in workflow.graph.edges if edge.to_node.name == "analysis_join"}
    assert predecessors == {"benefits_analyst", "risks_analyst", "questions_analyst"}

def test_static_llm_nodes_use_task_mode():
    for name in ("fixed", "conditional", "parallel"):
        agents = [item for item in create_workflow(name).graph.nodes if isinstance(item, LlmAgent)]
        assert agents and all(item.mode == "task" and item.model == MODEL_NAME for item in agents)

def test_loop_is_bounded():
    calls = 0
    def write(value: LoopWriterInput):
        nonlocal calls
        calls += 1
        return BriefDraft(brief=f"draft {value.iteration}")
    def reject(_):
        return ReviewDecision(approved=False, feedback="improve")
    _, decision, iterations = revision_cycle("request", write, reject)
    assert not decision.approved
    assert calls == iterations == MAX_REVISIONS

def test_loop_stops_on_approval():
    reviews = iter([ReviewDecision(approved=False, feedback="again"), ReviewDecision(approved=True, feedback="ready")])
    write = lambda value: BriefDraft(brief=f"draft {value.iteration}")
    draft, decision, iterations = revision_cycle("request", write, lambda _: next(reviews))
    assert draft.brief == "draft 2" and decision.approved and iterations == 2
