"""Expose the root agent so the ADK CLI can discover this application."""

from .agent import root_agent

__all__ = ["root_agent"]

