"""Local and hosted Gemini configuration."""

import os
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parent


def gemini_settings():
    """Read local settings on each run, with process settings taking precedence."""
    local = dotenv_values(ROOT / ".env", interpolate=False)
    api_key = os.getenv("GEMINI_API_KEY", "").strip() or (local.get("GEMINI_API_KEY") or "").strip()
    model = os.getenv("GEMINI_MODEL", "").strip() or (local.get("GEMINI_MODEL") or "").strip()
    return api_key, model
