"""Environment and constants loaded at the system boundary.

Defaults to MOCK mode so the whole pipeline runs with zero API keys.
Set WARMPATH_MOCK=0 and provide both keys to hit live APIs.
"""
from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

# Paths are resolved relative to the backend package, not the CWD, so the
# pipeline behaves identically whether launched via uvicorn or `python -m`.
BASE_DIR = Path(__file__).resolve().parent.parent  # .../backend

# Load environment from backend/.env explicitly, so it works no matter which
# directory the process is launched from. This is the ONE place env is loaded —
# every other module imports these values from config, never calls load_dotenv.
load_dotenv(BASE_DIR / ".env")

MOCK_MODE = os.getenv("WARMPATH_MOCK", "1") == "1"

# Watchlist is mode-split: real champions for live, a tiny fixture set for the
# zero-key mock fallback. Any champions*.json dropped into DATA_DIR is picked up
# automatically as a selectable watchlist (see watchlists.py).
DATA_DIR = BASE_DIR / "data"
DATA_PATH = DATA_DIR / ("champions.mock.json" if MOCK_MODE else "champions.live.json")
OUTPUT_DIR = BASE_DIR / "output"
OUTPUT_JSON = OUTPUT_DIR / "digest.json"
# Persistent history of every pipeline run (one JSON file per run).
RUNS_DIR = BASE_DIR / "runs"

CRUSTDATA_API_KEY = os.getenv("CRUSTDATA_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# The Briefing board surfaces only the top-N highest-scoring moves; the rest are
# tracked and logged (visible on the Activity page) but not pushed.
SURFACE_TOP_N = int(os.getenv("WARMPATH_SURFACE_TOP_N", "8"))

BASE_URL = "https://api.crustdata.com"
API_VERSION = "2025-11-01"
HEADERS = {
    "Authorization": f"Bearer {CRUSTDATA_API_KEY}",
    "x-api-version": API_VERSION,
    "Content-Type": "application/json",
}
REQUEST_TIMEOUT = 30

CLAUDE_MODEL = os.getenv("WARMPATH_CLAUDE_MODEL", "claude-sonnet-5")

# Give the "warmpath" logger its own stdout handler so every pipeline stage
# prints to the console when you run the server (or the CLI) — regardless of
# uvicorn's own log level. propagate=False avoids duplicate lines via the root.
LOG_LEVEL = os.getenv("WARMPATH_LOG_LEVEL", "INFO").upper()
_log = logging.getLogger("warmpath")
_log.setLevel(LOG_LEVEL)
if not _log.handlers:
    _handler = logging.StreamHandler(sys.stdout)
    _handler.setFormatter(logging.Formatter("%(asctime)s  %(levelname)-5s  %(message)s", "%H:%M:%S"))
    _log.addHandler(_handler)
_log.propagate = False


def require_live_keys() -> None:
    """Fail fast if live mode is requested without the required keys."""
    if MOCK_MODE:
        return
    missing = [
        name
        for name, value in (
            ("CRUSTDATA_API_KEY", CRUSTDATA_API_KEY),
            ("ANTHROPIC_API_KEY", ANTHROPIC_API_KEY),
        )
        if not value
    ]
    if missing:
        raise RuntimeError(
            f"Live mode requires: {', '.join(missing)}. "
            "Set them in backend/.env or run with WARMPATH_MOCK=1."
        )
