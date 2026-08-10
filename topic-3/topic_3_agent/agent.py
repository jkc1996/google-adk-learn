"""Define a tool-free classifier and independent grounding specialists."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any, Literal

from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.tools import google_maps_grounding, google_search, url_context
from pydantic import BaseModel, Field


load_dotenv()

MODEL_NAME = os.getenv("GOOGLE_MODEL", "gemini-2.5-flash")
MAPS_MCP_URL = "https://mapstools.googleapis.com/mcp"
MAPS_MCP_TOOL_NAMES = ["search_places", "lookup_weather", "compute_routes"]

SEARCH_INSTRUCTION = """You are a public-web research assistant.
Use Google Search for current, changing, obscure, or externally verifiable facts.
Base factual claims on returned sources, preserve citations, and never invent a URL.
If a request is ambiguous, ask a concise clarifying question.
"""

MAPS_INSTRUCTION = """You are a location and place research assistant.
Use native Google Maps grounding for place facts and recommendations.
Ask for a city or full place name when location is ambiguous. Preserve returned
Google Maps sources and never invent a Maps URL, Place ID, address, or coordinate.
"""

URL_INSTRUCTION = """You are a webpage analysis assistant.
Use URL Context to answer questions about complete URLs supplied by the user.
Base the answer only on successfully retrieved page content. Clearly say when a
URL cannot be retrieved, and never claim that an unavailable page was inspected.
"""

MCP_INSTRUCTION = """You are a structured travel-data assistant.
Use search_places for place discovery, lookup_weather for location-specific
weather, and compute_routes for route distance or duration. Ask for missing
locations or travel mode. Never invent Place IDs, coordinates, Maps links,
weather values, routes, distances, or durations; use only MCP results.
"""

ROUTER_INSTRUCTION = """Classify the user's request into exactly one route.
- search: current events, public-web research, changing or verifiable facts.
- maps: place facts, recommendations, addresses, hours, ratings, or nearby places.
- url: analysis of one or more complete http:// or https:// URLs from the user.
- mcp: explicit structured place search, weather, route, distance, or duration.
- clarify: the request cannot be assigned reliably or lacks essential information.

Return only the structured routing decision. Do not answer the request, research
it, call another agent, or invent missing details. Complete URLs normally take
priority. When recent context shows that the user is answering a specialist's
question, keep the previous route. Switch routes only for a clearly new request.
For clarify, provide one concise clarification question.
"""


class RoutingDecision(BaseModel):
    """Validated output produced by the tool-free routing model."""

    route: Literal["search", "maps", "url", "mcp", "clarify"]
    reason: str = Field(min_length=1, description="Short reason for this route.")
    clarification_question: str | None = Field(
        default=None,
        description="One question for the user when route is clarify.",
    )


def create_google_search_agent() -> LlmAgent:
    """Return a Gemini agent containing only native Google Search grounding."""
    return LlmAgent(
        name="google_search_grounding_agent",
        description="Researches current public-web information with Google Search.",
        model=MODEL_NAME,
        instruction=SEARCH_INSTRUCTION,
        tools=[google_search],
    )


def create_google_maps_agent() -> LlmAgent:
    """Return a Gemini agent containing only native Google Maps grounding."""
    return LlmAgent(
        name="google_maps_grounding_agent",
        description="Answers place questions using native Google Maps grounding.",
        model=MODEL_NAME,
        instruction=MAPS_INSTRUCTION,
        tools=[google_maps_grounding],
    )


def create_url_context_agent() -> LlmAgent:
    """Return a Gemini agent containing only native URL Context."""
    return LlmAgent(
        name="url_context_grounding_agent",
        description="Reads and explains webpages explicitly supplied by the user.",
        model=MODEL_NAME,
        instruction=URL_INSTRUCTION,
        tools=[url_context],
    )


def create_maps_mcp_toolset(api_key: str | None = None) -> Any:
    """Create the Google Maps Grounding Lite MCP toolset."""
    key = api_key if api_key is not None else os.getenv("GOOGLE_MAPS_API_KEY")
    if not key:
        raise ValueError(
            "The mcp route requires GOOGLE_MAPS_API_KEY. Enable the Maps "
            "Grounding Lite API and add its key to topic-3/.env."
        )
    try:
        from google.adk.tools.mcp_tool.mcp_session_manager import (
            StreamableHTTPConnectionParams,
        )
        from google.adk.tools.mcp_tool.mcp_toolset import McpToolset
    except ModuleNotFoundError as error:
        raise ImportError(
            "The mcp route requires google-adk[mcp]. Install "
            "topic-3/requirements.txt."
        ) from error

    return McpToolset(
        connection_params=StreamableHTTPConnectionParams(
            url=MAPS_MCP_URL,
            headers={
                "X-Goog-Api-Key": key,
                "Content-Type": "application/json",
                "Accept": "application/json, text/event-stream",
            },
        ),
        tool_filter=MAPS_MCP_TOOL_NAMES,
    )


def create_maps_mcp_agent(api_key: str | None = None) -> LlmAgent:
    """Return a Maps MCP agent with authoritative local runtime context."""
    now = datetime.now().astimezone()
    instruction = f"""{MCP_INSTRUCTION}

Runtime context supplied by the application:
- Current local date and time: {now.isoformat()}
- Current local timezone: {now.tzname() or "unknown"}
Resolve relative dates such as today, tomorrow, and five days from now from this
runtime value. Weather dates are interpreted in the requested location's local
timezone. Daily forecasts are supported only through the next 10 days.
"""
    return LlmAgent(
        name="google_maps_mcp_agent",
        description="Uses structured Google Maps MCP place, weather, and route data.",
        model=MODEL_NAME,
        instruction=instruction,
        tools=[create_maps_mcp_toolset(api_key)],
    )


def create_routing_agent() -> LlmAgent:
    """Return a tool-free classifier; Python executes its selected specialist."""
    return LlmAgent(
        name="grounding_request_classifier",
        description="Classifies requests without answering or researching them.",
        model=MODEL_NAME,
        instruction=ROUTER_INSTRUCTION,
        tools=[],
        sub_agents=[],
        output_schema=RoutingDecision,
        output_key="routing_decision",
    )


# ADK discovery receives only the classifier. The terminal application performs
# a second independent run with the chosen specialist as its root agent.
root_agent = create_routing_agent()