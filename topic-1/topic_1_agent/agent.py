"""Define the Topic 1 store assistant and its ADK entry point."""

import os

from dotenv import load_dotenv
from google.adk.agents import LlmAgent

from .tools import calculate_order_quote, search_catalog


# Loading here supports the CLI as well as direct imports from run_demo.py.
load_dotenv()

MODEL_NAME = os.getenv("GOOGLE_MODEL", "gemini-2.5-flash")

AGENT_INSTRUCTION = """
You are a concise learning-store assistant for a deterministic sample catalog.

Tool rules:
1. Call `search_catalog` whenever the user asks what products are available,
   searches by a name/category, or needs an exact product ID. Use a sensible
   `max_results` between 1 and 10.
2. Call `calculate_order_quote` whenever the user asks for a price or quote and
   an exact product ID is known. Pass `NONE` if no discount code was supplied.
3. If a quote request names a product but does not provide its ID, first call
   `search_catalog`, then use the returned ID with `calculate_order_quote`.
4. Never invent products, IDs, prices, discounts, or tool results.
5. When a tool returns `status="error"`, explain its safe error message and tell
   the user what valid information is needed. Do not claim the operation worked.
6. After successful tool use, turn the structured tool result into a short,
   friendly answer. Clearly label all currency amounts as USD.
7. Answer simple greetings or questions about your purpose without calling a
   tool. Stay within catalog discovery and quote calculation.
""".strip()


# `root_agent` is the conventional symbol discovered by `adk web` and `adk run`.
root_agent = LlmAgent(
    name="store_assistant",
    description=(
        "Searches a deterministic learning catalog and calculates structured "
        "single-product order quotes."
    ),
    model=MODEL_NAME,
    instruction=AGENT_INSTRUCTION,
    tools=[search_catalog, calculate_order_quote],
    output_key="last_agent_response",
)

