"""End-to-end orchestration: seed -> detect -> enrich -> score -> explain.

`iter_pipeline()` is an event generator — it yields `log`, `progress`, and a
final `result` event as it runs, which powers the SSE stream so the UI can show
live logs + a progress bar. `run_pipeline()` drains it and returns just the
digest (used by the CLI and any non-streaming caller).
"""
from __future__ import annotations

import json
import logging
from collections.abc import Callable, Iterator
from datetime import datetime, timezone
from pathlib import Path

from . import config, watchlists
from . import crustdata_client as api
from .claude_layer import explain_and_draft
from .detect import current_employer_of, detect_move
from .enrich import build_intel
from .models import Champion
from .scoring import churn_risk, score_fit

log = logging.getLogger("warmpath")


def load_champions(path: Path | None = None) -> list[Champion]:
    raw = json.loads((path or config.DATA_PATH).read_text())
    return [
        Champion(
            name=c["name"],
            linkedin_url=c["linkedin_url"],
            last_known_employer=c["last_known_employer"],
            customer_account=c["customer_account"],
        )
        for c in raw["champions"]
    ]


def _log_event(level: str, stage: str, message: str, champion: str = "") -> dict:
    """Build a log event and mirror it to the console. Does not accumulate —
    the caller collects events into the final payload."""
    entry = {
        "level": level,
        "stage": stage,
        "message": message,
        "champion": champion,
        "ts": datetime.now(timezone.utc).isoformat(),
    }
    getattr(log, level.lower(), log.info)("%s | %s %s", stage, champion, message)
    return {"type": "log", "log": entry}


def _process(champion: Champion) -> Iterator[dict]:
    """Yield log events for one champion; the final yield is an `entry` event
    carrying the digest row (or None if no move / failure)."""
    name = champion.name
    try:
        person = api.person_enrich(champion.linkedin_url)
        current = current_employer_of(person)
        move = detect_move(champion, current)
        if not move.moved:
            yield _log_event("INFO", "detect", f"no move — still at {champion.last_known_employer}", name)
            yield {"type": "entry", "entry": None}
            return

        yield _log_event("INFO", "detect", f"{move.old_employer} → {move.new_employer}", name)
        intel = build_intel(move.new_employer)
        yield _log_event(
            "INFO", "enrich",
            f"{intel.name}: headcount={intel.headcount}, hiring={intel.open_roles_count}, funding={intel.funding_stage}",
            name,
        )
        score = score_fit(intel)
        yield _log_event("INFO", "score", f"{intel.name} → {score.value} {score.bucket}", name)

        # If Claude fails after retries, explain_and_draft raises — caught by the
        # outer except below, which drops this champion from the run rather than
        # showing a fabricated draft. No silent "fallback" path in live mode.
        insight = explain_and_draft(name, move.old_employer, move.new_employer, intel, score)
        source = insight.get("source", "unknown")
        yield _log_event("INFO", "claude", f"drafted explanations + messages ({source})", name)

        yield {
            "type": "entry",
            "entry": {
                "champion": name,
                "customer_account": champion.customer_account,
                "old_employer": move.old_employer,
                "new_employer": move.new_employer,
                "churn_risk": churn_risk(),
                "surfaced": False,
                "score": {"value": score.value, "bucket": score.bucket, "reasons": list(score.reasons)},
                "intel": {
                    "headcount": intel.headcount,
                    "funding_stage": intel.funding_stage,
                    "funding_total_usd": intel.funding_total_usd,
                    "industry": intel.industry,
                    "headcount_growth_pct": intel.headcount_growth_pct,
                    "is_hiring": intel.is_hiring,
                    "open_roles": list(intel.open_roles),
                    "open_roles_count": intel.open_roles_count,
                    "web_fact": intel.web_fact,
                },
                "insight_source": source,
                "churn_alert": insight["churn_alert"],
                "expansion_opportunity": insight["expansion_opportunity"],
            },
        }
    except Exception as exc:  # noqa: BLE001 — one bad champion must not sink the run
        yield _log_event("ERROR", "pipeline", f"failed: {exc}", name)
        yield {"type": "entry", "entry": None}


def iter_pipeline(
    watchlist_path: Path | None = None, should_stop: Callable[[], bool] | None = None
) -> Iterator[dict]:
    """Yield log / progress / result events as the pipeline runs.

    Cancellation: `should_stop()` is checked before starting each champion. The
    caller (main.py) runs this generator on a background thread and sets a flag
    when the client disconnects — a plain `GeneratorExit` doesn't reach a
    separate thread, so this explicit check is what makes Abort work when the
    pipeline is driven off-thread (needed for the SSE heartbeat, see main.py).
    On stop, no `result` event fires, so nothing is saved to history.
    """
    config.require_live_keys()
    logs: list[dict] = []
    wl_name = (watchlist_path or config.DATA_PATH).name
    watchlist = {"key": wl_name, "label": watchlists.label_for(wl_name)}

    def emit(event: dict) -> dict:
        if event["type"] == "log":
            logs.append(event["log"])
        return event

    yield emit(_log_event("INFO", "run", f"pipeline starting (mock={config.MOCK_MODE})"))
    champions = load_champions(watchlist_path)
    total = len(champions)
    yield emit(_log_event("INFO", "run", f"tracking {total} champions ({watchlist['label']})"))
    yield {"type": "progress", "done": 0, "total": total, "phase": "enriching"}

    entries: list[dict] = []
    for i, champion in enumerate(champions):
        if should_stop is not None and should_stop():
            yield emit(_log_event("WARN", "run", f"stopped early after {i}/{total} champions (aborted)"))
            return
        for event in _process(champion):
            if event["type"] == "entry":
                if event["entry"] is not None:
                    entries.append(event["entry"])
            else:
                yield emit(event)
        yield {"type": "progress", "done": i + 1, "total": total, "champion": champion.name, "phase": "enriching"}

    entries.sort(key=lambda e: e["score"]["value"], reverse=True)
    for idx, entry in enumerate(entries):
        entry["surfaced"] = idx < config.SURFACE_TOP_N
    surfaced = sum(1 for e in entries if e["surfaced"])

    buckets: dict[str, int] = {}
    for e in entries:
        b = e["score"]["bucket"]
        buckets[b] = buckets.get(b, 0) + 1

    yield emit(_log_event("INFO", "run", f"{len(entries)} moves detected — surfacing top {surfaced}"))

    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "mock" if config.MOCK_MODE else "live",
        "watchlist": watchlist,
        "surface_top_n": config.SURFACE_TOP_N,
        "stats": {
            "tracked": total,
            "moves": len(entries),
            "surfaced": surfaced,
            "buckets": buckets,
        },
        "entries": entries,
        "logs": logs,
    }
    yield {"type": "result", "digest": payload}


def run_pipeline() -> dict:
    """Drain the event generator and return just the final digest."""
    payload: dict | None = None
    for event in iter_pipeline():
        if event["type"] == "result":
            payload = event["digest"]
    assert payload is not None
    return payload


def main() -> None:
    payload = run_pipeline()
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    config.OUTPUT_JSON.write_text(json.dumps(payload, indent=2))
    log.info("wrote %d entries -> %s", len(payload["entries"]), config.OUTPUT_JSON)


if __name__ == "__main__":
    main()
