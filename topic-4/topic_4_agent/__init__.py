"""Expose Topic 4's default agent and pattern registry."""

from .agent import PATTERNS, create_pattern, root_agent

__all__ = ["PATTERNS", "create_pattern", "root_agent"]