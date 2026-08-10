"""ADK-discoverable default agent and public pattern registry."""

from .registry import PATTERNS, create_pattern
from .single import create_single_agent


root_agent = create_single_agent()

__all__ = ["PATTERNS", "create_pattern", "root_agent"]