"""Persistent JSON run store.

Every completed pipeline run is saved to `backend/runs/run-<timestamp>.json`
with a sequence number, so the UI can list past runs (Run 1, Run 2, …) and
re-open any of them without re-running the pipeline (no API credits spent).
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from . import config

_RUN_ID_RE = re.compile(r"^run-[0-9T]+$")  # guards against path traversal


def _ensure() -> None:
    config.RUNS_DIR.mkdir(parents=True, exist_ok=True)


def list_runs() -> list[dict]:
    """Return run metadata (no full digest), newest first."""
    _ensure()
    metas: list[dict] = []
    for path in config.RUNS_DIR.glob("run-*.json"):
        try:
            data = json.loads(path.read_text())
        except (json.JSONDecodeError, OSError):
            continue
        metas.append({k: data.get(k) for k in ("id", "seq", "generated_at", "mode", "stats", "watchlist")})
    metas.sort(key=lambda m: m.get("seq") or 0, reverse=True)
    return metas


def save_run(payload: dict) -> dict:
    """Persist a digest payload as a new run; return its metadata."""
    _ensure()
    runs = list_runs()
    seq = (runs[0]["seq"] + 1) if runs else 1
    run_id = "run-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f")
    meta = {
        "id": run_id,
        "seq": seq,
        "generated_at": payload.get("generated_at"),
        "mode": payload.get("mode"),
        "watchlist": payload.get("watchlist"),
        "stats": payload.get("stats"),
    }
    (config.RUNS_DIR / f"{run_id}.json").write_text(json.dumps({**meta, "digest": payload}, indent=2))
    return meta


def get_run(run_id: str) -> dict | None:
    """Return the full digest for a run id, or None if missing/invalid."""
    if not _RUN_ID_RE.match(run_id):
        return None
    path = config.RUNS_DIR / f"{run_id}.json"
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text()).get("digest")
    except (json.JSONDecodeError, OSError):
        return None
