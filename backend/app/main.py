"""FastAPI service exposing the Warm Path digest + run history.

GET  /api/health        -> liveness + current mode
GET  /api/runs          -> metadata for every saved run (newest first)
GET  /api/runs/{run_id} -> the full digest for one run
GET  /api/stream        -> run the pipeline now (SSE: log/progress/result), saved to history
"""
from __future__ import annotations

import json
import logging
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import FileResponse, StreamingResponse
from starlette.staticfiles import StaticFiles

from . import config, store, watchlists
from .pipeline import iter_pipeline

log = logging.getLogger("warmpath")

app = FastAPI(title="Warm Path", version="0.2.0")

# Vite dev server origins — the React app fetches from here in development.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "mode": "mock" if config.MOCK_MODE else "live"}


@app.get("/api/watchlists")
def watchlist_options() -> list[dict]:
    return watchlists.list_watchlists()


@app.get("/api/runs")
def runs() -> list[dict]:
    return store.list_runs()


@app.get("/api/runs/{run_id}")
def run(run_id: str) -> dict:
    digest = store.get_run(run_id)
    if digest is None:
        raise HTTPException(status_code=404, detail=f"run {run_id} not found")
    return digest


@app.get("/api/stream")
def stream(watchlist: str | None = None) -> StreamingResponse:
    """Run the pipeline now and stream `log` / `progress` events, then a final
    `result` event with the digest. The completed run is saved to history.
    This is the only endpoint that spends API credits, and only on demand.

    Abort: if the client closes the connection mid-run, the generator stops at
    its next yield and no `result` fires — so an aborted run is not saved.
    """
    path = watchlists.resolve(watchlist)
    if path is None:  # an invalid watchlist key was supplied

        def bad():
            msg = f"unknown watchlist: {watchlist}"
            yield f"data: {json.dumps({'type': 'error', 'message': msg})}\n\n"

        return StreamingResponse(bad(), media_type="text/event-stream")

    def gen():
        try:
            for event in iter_pipeline(path):
                if event["type"] == "result":
                    meta = store.save_run(event["digest"])
                    event = {**event, "run": meta}
                yield f"data: {json.dumps(event)}\n\n"
        except GeneratorExit:  # client aborted — stop quietly, save nothing
            log.info("stream aborted by client")
            raise
        except Exception as exc:  # noqa: BLE001 — surface as a stream error event
            log.exception("stream pipeline failed")
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)})}\n\n"

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )


# --- serve the built React app (Docker/production) ----------------------------
# In local dev the Vite server serves the UI, so this only activates when a
# built bundle exists. Registered last so /api/* routes take precedence.
class _SPAStaticFiles(StaticFiles):
    """Static files with SPA fallback: unknown paths return index.html so
    client-side routes (/activity) work on a hard refresh."""

    async def get_response(self, path: str, scope):
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            if exc.status_code == 404:
                return FileResponse(os.path.join(str(self.directory), "index.html"))
            raise


_STATIC_DIR = config.BASE_DIR / "static"
if _STATIC_DIR.is_dir():
    app.mount("/", _SPAStaticFiles(directory=str(_STATIC_DIR), html=True), name="spa")
    log.info("serving built frontend from %s", _STATIC_DIR)