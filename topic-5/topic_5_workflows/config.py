"""Shared configuration for Topic 5 workflow examples."""

import os

from dotenv import load_dotenv


load_dotenv()

MODEL_NAME = os.getenv("GOOGLE_MODEL", "gemini-2.5-flash")
DEFAULT_PROMPT = (
    "Create a short project brief for an internal AI assistant that helps "
    "employees find company policies."
)
MAX_REVISIONS = 3
