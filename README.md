# Warm Path — Champion-Move Intelligence Engine

**One event, two actions.** Track a customer's champions (their internal advocates). When one changes companies, fire two insights from that single event:

1. **Churn alert** at the old company — you lost your advocate, the renewal is at risk.
2. **Ranked expansion opportunity** at the new company — your champion already loves you, so it's a warm intro to a new logo, scored by how much it's worth chasing.

The thesis: these CS agents don't fail on data or on the LLM — they fail on **noise and trust**. Surface 40 "at-risk" accounts and a human can't act, stops believing it, and it dies. This is the smallest slice that solves both: one high-signal event, **scored deterministically in code** and **explained by Claude**, rendered as a calm two-card briefing.

> **The LLM explains, it doesn't decide.** The score is computed in Python; Claude only explains that score and drafts the outreach. That split keeps the ranking defensible.

---

## Architecture

```
data/champions.json   seed watchlist (champion + last-known employer)
        │
  person/enrich  →  detect a move (current employer ≠ last known)   ← Watcher stand-in
        │
  company/enrich   → size / funding / growth  (ICP fit)
  job/search       → open roles               (buying signal)
  web/search/live  → one fresh fact           (personalization)
        │
  scoring.py       → deterministic fit + buying-signal → 0-100 + bucket  (NO LLM)
        │
  claude_layer.py  → explain the score + draft both messages (JSON)      (LLM, no scoring)
        │
  FastAPI /api/digest  →  React digest: two cards per move
```

**Backend** — Python + FastAPI (`backend/`). **Frontend** — React + TypeScript + Vite (`frontend/`).

### The trigger (honest framing)

In production this triggers off **Watcher** — subscribe to each champion and get a webhook on the job change. Watcher is enterprise-gated and still early, so here the trigger is **simulated with a `person/enrich` diff against the last-known employer** — which produces the identical event Watcher would. The point isn't the trigger; it's what happens after: the scoring, the dual insight, the drafted action.

**How the diff is seeded — and its real limitation.** `detect.py` compares each champion's live current employer (fetched fresh via `person/enrich` on every pipeline run) against `last_known_employer`, a value stored in the watchlist JSON. For every champion in `backend/data/champions*.json`, `last_known_employer` was deliberately set to their **genuine past employer** (pulled from Crustdata's own `past_employers` data), so the diff against their real current employer produces a move on the very first run — that's what makes the demo runnable without a live Watcher subscription sitting around for weeks waiting for someone to actually change jobs.

The gap this creates: **there is no recency check.** Crustdata's `past_employers[0]` is simply "their most recent recorded past employer" — it carries no timestamp, so a stored "move" could reflect something that happened last month or eight years ago. A real Watcher-driven trigger only fires on an *actual, fresh* job change; this simulation instead re-detects the same historical change every time the pipeline runs, since `last_known_employer` never updates in the seed file. This is a second, more specific instance of the same simplification called out above — the trigger is stood in for, and standing it in this way also means "freshness" is assumed, not verified. It doesn't affect anything downstream: scoring, the churn/expansion split, and the Claude explain layer all operate identically regardless of how old the underlying move actually is.

See [`docs/watchlist-data-methods.md`](docs/watchlist-data-methods.md) for exactly how each watchlist's champions were sourced and verified against the live API.

---

## Running it

### Option A — Docker (one container, easiest)

Single image: FastAPI serves the API at `/api` and the built React app at `/`.

```bash
docker build -t warmpath .

# mock mode — no keys needed, runs on fixtures
docker run --rm -p 8000:8000 warmpath

# live mode — real Crustdata + Claude
docker run --rm -p 8000:8000 \
  -e WARMPATH_MOCK=0 \
  -e CRUSTDATA_API_KEY=cd_... \
  -e ANTHROPIC_API_KEY=sk-ant-... \
  warmpath
```

Open **http://localhost:8000**. Pipeline logs stream in the container output.

### Option B — Local dev (two terminals, hot reload)

**Terminal 1 — backend** (logs print here):
```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — frontend:**
```bash
cd frontend
npm install
npm run dev            # http://localhost:5173  (proxies /api -> backend)
```

Open **http://localhost:5173**. CLI-only run (writes `backend/output/digest.json`, no server):
`cd backend && python -m app.pipeline`.

### Mock vs live

Default is **mock** (`WARMPATH_MOCK=1`) — instant, zero keys, 3 fixture champions. For live, set `WARMPATH_MOCK=0` and provide both keys (Docker `-e` flags above, or `backend/.env` for local dev):

```
# backend/.env
CRUSTDATA_API_KEY=cd_...
ANTHROPIC_API_KEY=sk-ant-...
WARMPATH_MOCK=0
```

Live mode tracks the real watchlist in `backend/data/champions.live.json` (12 real public profiles) and surfaces the top `WARMPATH_SURFACE_TOP_N` (default 8) by score. Auth is `Authorization: Bearer <key>` + `x-api-version: 2025-11-01`. Replace the watchlist with your own verified champions for a real engagement.

---

## Scoring (deterministic, in `backend/app/scoring.py`)

| Component | Weight | Signal |
|---|---|---|
| ICP size sweet spot (50–1500 headcount) | +30 | `company/enrich` |
| Recently / early-stage funded | +25 | `company/enrich` |
| Growing headcount (≥15%) | +20 | `company/enrich` |
| Actively hiring | +25 | `job/search` |

Buckets: **PRIORITIZE** ≥70 · **CONSIDER** 40–69 · **NOTE** <40. Churn risk at the old account is auto-set **HIGH** (the advocate left).

---

## Tests

```bash
cd backend && .venv/bin/python -m pytest -q
```

Deterministic units cover move detection (normalization, empty/same employer) and scoring (high-fit, low-fit, buying-signal contribution, missing fields).

---

## Generalizes beyond this slice

One signal wired into a general pattern: **detect a change on a tracked entity → score the opportunity → explain it → draft the action.** Champion-departure is the slice built here; swap the trigger and scoring rule and the same engine handles funding events, exec hires, or portfolio-company changes.

**Out of scope (Phase 1):** live Watcher webhooks, Phase-2 network warm paths (Posts API), multi-customer, feedback-loop weight tuning.