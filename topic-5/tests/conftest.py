"""Ensure Topic 5 modules are importable during local tests."""
import sys
from pathlib import Path
TOPIC_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOPIC_ROOT))
