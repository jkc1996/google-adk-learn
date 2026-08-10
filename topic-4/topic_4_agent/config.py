"""Shared configuration for Topic 4 execution-pattern examples."""

import os

from dotenv import load_dotenv


load_dotenv()

MODEL_NAME = os.getenv("GOOGLE_MODEL", "gemini-3.5-flash-lite")
DEFAULT_PROMPT = (
    "Create a short project brief for an internal AI assistant that helps "
    "employees find company policies."
)