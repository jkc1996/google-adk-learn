"""Configuration tests for the persistent math agent."""

from topic_2_agent.agent import MODEL_NAME, root_agent


def test_agent_registers_only_the_calculator_and_no_output_state() -> None:
    assert root_agent.name == "math_assistant"
    assert root_agent.model == MODEL_NAME
    assert "arithmetic" in root_agent.description.lower()
    assert "math assistant" in root_agent.instruction.lower()
    assert [tool.__name__ for tool in root_agent.tools] == ["calculate"]
    assert root_agent.output_key is None

