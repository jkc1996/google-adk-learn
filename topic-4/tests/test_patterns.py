"""Offline configuration tests for all six execution patterns."""

from google.adk.agents import LlmAgent, LoopAgent, ParallelAgent, SequentialAgent
from google.adk.tools.agent_tool import AgentTool

from topic_4_agent.config import MODEL_NAME
from topic_4_agent.registry import PATTERNS, create_pattern


def test_registry_exposes_exactly_six_patterns() -> None:
    assert list(PATTERNS) == [
        "single",
        "sequential",
        "parallel",
        "loop",
        "agent-tool",
        "orchestrator",
    ]


def test_single_pattern_is_one_llm_agent() -> None:
    agent = create_pattern("single")
    assert isinstance(agent, LlmAgent)
    assert agent.model == MODEL_NAME
    assert agent.sub_agents == []
    assert agent.output_key == "single_brief"


def test_sequential_pattern_has_fixed_order_and_state_keys() -> None:
    workflow = create_pattern("sequential")
    assert isinstance(workflow, SequentialAgent)
    assert [agent.name for agent in workflow.sub_agents] == [
        "sequential_planner",
        "sequential_writer",
        "sequential_reviewer",
    ]
    assert [agent.output_key for agent in workflow.sub_agents] == [
        "brief_plan",
        "brief_draft",
        "final_brief",
    ]


def test_parallel_pattern_has_independent_branches_then_synthesis() -> None:
    workflow = create_pattern("parallel")
    assert isinstance(workflow, SequentialAgent)
    parallel, synthesis = workflow.sub_agents
    assert isinstance(parallel, ParallelAgent)
    assert [agent.name for agent in parallel.sub_agents] == [
        "benefits_analyst",
        "risks_analyst",
        "questions_analyst",
    ]
    assert len({agent.output_key for agent in parallel.sub_agents}) == 3
    assert synthesis.output_key == "parallel_brief"


def test_loop_pattern_is_bounded_and_reviewer_can_exit() -> None:
    workflow = create_pattern("loop")
    assert isinstance(workflow, LoopAgent)
    assert workflow.max_iterations == 3
    writer, reviewer = workflow.sub_agents
    assert writer.output_key == "loop_draft"
    assert reviewer.output_key == "loop_feedback"
    assert [tool.__name__ for tool in reviewer.tools] == ["exit_loop"]


def test_agent_tool_wraps_specialist_and_parent_keeps_output() -> None:
    coordinator = create_pattern("agent-tool")
    assert isinstance(coordinator, LlmAgent)
    assert len(coordinator.tools) == 1
    tool = coordinator.tools[0]
    assert isinstance(tool, AgentTool)
    assert tool.agent.name == "brief_analysis_specialist"
    assert coordinator.output_key == "coordinator_brief"


def test_orchestrator_has_described_unique_specialists() -> None:
    orchestrator = create_pattern("orchestrator")
    assert isinstance(orchestrator, LlmAgent)
    assert orchestrator.tools == []
    assert [agent.name for agent in orchestrator.sub_agents] == [
        "orchestrated_planner",
        "orchestrated_writer",
        "orchestrated_reviewer",
    ]
    assert len({agent.description for agent in orchestrator.sub_agents}) == 3
    assert all(agent.description for agent in orchestrator.sub_agents)