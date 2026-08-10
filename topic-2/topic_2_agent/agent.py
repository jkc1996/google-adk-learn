"""Define the math assistant used by the persistent chat application."""

import os

from dotenv import load_dotenv
from google.adk.agents import LlmAgent

from .tools import calculate


load_dotenv()
MODEL_NAME = os.getenv("GOOGLE_MODEL", "gemini-2.5-flash")

root_agent = LlmAgent(
    name="math_assistant",
    description="Helps users solve basic arithmetic problems using a calculator tool.",
    model=MODEL_NAME,
    instruction=(
        "You are a helpful math assistant. Use the `calculate` tool for every "
        "arithmetic calculation involving two numbers. Explain the tool's result "
        "clearly and concisely. Ask for clarification when a request is ambiguous. "
        "Never invent or independently calculate a result. If the requested "
        "operation is unsupported, explain that you support only addition, "
        "subtraction, multiplication, and division."
    ),
    tools=[calculate],
)
