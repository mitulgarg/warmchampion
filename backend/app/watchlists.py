"""Discover selectable champion watchlists.

Any `champions*.json` file dropped into `data/` becomes a selectable watchlist —
no code change needed. The dropdown in the UI is populated from `list_watchlists()`.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import config

# A watchlist key is just its filename; guard it against path traversal.
_KEY_RE = re.compile(r"^champions[a-zA-Z0-9._-]*\.json$")


def label_for(filename: str) -> str:
    """champions.live.json -> 'live', champions.mock.json -> 'mock',
    champions.json -> 'default', champions.eu-tech.json -> 'eu tech'."""
    stem = filename[:-5] if filename.endswith(".json") else filename
    if stem == "champions":
        return "default"
    if stem.startswith("champions."):
        stem = stem[len("champions.") :]
    return stem.replace("_", " ").replace("-", " ")


def list_watchlists() -> list[dict]:
    out: list[dict] = []
    for path in sorted(config.DATA_DIR.glob("champions*.json")):
        try:
            data = json.loads(path.read_text())
            count = len(data.get("champions", []))
        except (json.JSONDecodeError, OSError):
            continue
        out.append({"key": path.name, "label": label_for(path.name), "count": count})
    return out


def resolve(key: str | None) -> Path | None:
    """Return the file path for a watchlist key, or None if the key is invalid.
    A missing key resolves to the mode default (config.DATA_PATH)."""
    if not key:
        return config.DATA_PATH
    if not _KEY_RE.match(key):
        return None
    path = config.DATA_DIR / key
    if path.parent != config.DATA_DIR or not path.is_file():
        return None
    return path