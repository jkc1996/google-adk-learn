"""Tests for agent configuration and model-facing tool declarations."""

from google.adk.tools import FunctionTool

from topic_1_agent.agent import AGENT_INSTRUCTION, root_agent


def test_root_agent_configuration() -> None:
    assert root_agent.name == "store_assistant"
    assert root_agent.description
    assert root_agent.model
    assert root_agent.instruction == AGENT_INSTRUCTION
    assert root_agent.output_key == "last_agent_response"
    # ADK keeps native Python functions here and wraps them at execution time.
    assert [tool.__name__ for tool in root_agent.tools] == [
        "search_catalog",
        "calculate_order_quote",
    ]


def test_tool_declarations_derive_schema_and_hide_tool_context() -> None:
    wrapped_tools = [FunctionTool(tool) for tool in root_agent.tools]
    declarations = {tool.name: tool._get_declaration() for tool in wrapped_tools}

    search = declarations["search_catalog"]
    quote = declarations["calculate_order_quote"]
    assert search is not None and quote is not None
    assert "Search the sample catalog" in search.description
    assert set(search.parameters_json_schema["properties"]) == {"query", "max_results"}
    assert set(quote.parameters_json_schema["properties"]) == {
        "product_id",
        "quantity",
        "discount_code",
    }
    assert "tool_context" not in search.parameters_json_schema["properties"]
    assert "tool_context" not in quote.parameters_json_schema["properties"]
