"""Agent-as-a-tool execution pattern."""

from google.adk.agents import LlmAgent
from google.adk.tools.agent_tool import AgentTool

from .config import MODEL_NAME


def create_agent_tool_workflow() -> LlmAgent:
    """Create a coordinator that invokes a brief analyst as a tool."""
    analyst = LlmAgent(
        name="brief_analysis_specialist",
        description="Analyzes a project request and returns structured considerations.",
        model=MODEL_NAME,
        instruction=(
            "Analyze the requested project. Return its goal, audience, major "
            "constraint, and one success measure."
        ),
        output_key="specialist_analysis",
    )
    coordinator = LlmAgent(
        name="agent_tool_coordinator",
        description="Owns the conversation and uses a specialist when needed.",
        model=MODEL_NAME,
        instruction=(
            "For project-brief requests, call brief_analysis_specialist. Then use "
            "its returned analysis to write the final concise project brief. "
            "You retain control and answer the user."
        ),
        tools=[AgentTool(agent=analyst)],
        output_key="coordinator_brief",
    )
    return coordinator