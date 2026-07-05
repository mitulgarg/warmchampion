# Implementation Report: Warm Path — Champion-Move Intelligence Engine (Phase 1)

> **This report was written at the end of the initial Phase-1 build.** Everything below the "Post-Phase-1 Additions" section is the original, unedited report — kept as a historical record of that session. See that section for what was built afterward; it's the accurate description of the app as it stands today.

## Summary
Built the full Phase-1 slice end-to-end: a FastAPI backend that detects a champion's job move (person-enrich diff — the Watcher stand-in), enriches the new company, computes a deterministic ICP-fit + buying-signal score, and calls Claude to explain the score and draft both messages; plus a React + TypeScript (Vite) digest UI that renders two cards per move. Runs fully in mock mode with zero API keys; live mode is a flag flip.

## Assessment vs Reality
| Metric | Predicted (Plan) | Actual |
|---|---|---|
| Complexity | Medium (~15 files) | Medium — 27 files (frontend split into more components + Vite config) |
| Confidence | 8/10 single-pass mock | Met — mock build passed first run |
| Frontend | Static HTML (plan) → React+TS (user change) | React + TypeScript + Vite |
| Backend | Script writing JSON | FastAPI service (+ CLI fallback retained) |

## Tasks Completed
| # | Task | Status | Notes |
|---|---|---|---|
| 1 | Scaffold + config | ✅ Complete | Paths anchored to package dir; mock default |
| 2 | Models | ✅ Complete | Frozen dataclasses |
| 3 | Crustdata client (live + mock) | ✅ Complete | Endpoint paths isolated as constants w/ `TODO(live)`; normalizers added |
| 4 | Detection (Watcher stand-in) | ✅ Complete | Company-name normalization |
| 5 | Enrichment | ✅ Complete | Graceful degradation on missing web fact |
| 6 | Deterministic scoring | ✅ Complete | Pure, named thresholds; 3-way bucket spread verified |
| 7 | Claude layer (explain + draft, never score) | ✅ Complete | JSON-only prompt; fence-safe parse; mock response |
| 8 | Pipeline orchestration | ✅ Complete | Ranks entries desc by score |
| 9 | Digest UI | ✅ Complete | **Deviation:** React+TS components instead of single HTML |
| 10 | README + end-to-end | ✅ Complete | Mock + live instructions, honest framing |

## Validation Results
| Level | Status | Notes |
|---|---|---|
| Static Analysis | ✅ Pass | `tsc -b` clean; Python imports clean |
| Unit Tests | ✅ Pass | 10 tests (detect + scoring) |
| Build | ✅ Pass | Vite build: CSS 2.38 kB gz, JS 47.7 kB gz (within budget) |
| Integration | ✅ Pass | uvicorn + Vite; `/api/digest` via proxy returns 3 entries |
| Edge Cases | ✅ Pass | empty employer skip, missing fields, no web fact |
| Visual | ✅ Pass | Headless screenshot: 3 ranked moves, two cards each |

## Files Changed (created)
Backend: `app/{__init__,config,models,mock_data,crustdata_client,detect,enrich,scoring,claude_layer,pipeline,main}.py`, `data/champions.json`, `tests/{test_detect,test_scoring}.py`, `requirements.txt`, `.env.example`
Frontend: `package.json`, `vite.config.ts`, `tsconfig*.json`, `index.html`, `src/{main,App,api,types}.tsx/ts`, `src/components/{ScoreChip,DraftMessage,Signals,ChurnCard,ExpansionCard,MoveSection}.tsx`, `src/styles/{tokens,app}.css`
Root: `README.md`, `.gitignore`

## Deviations from Plan
1. **Frontend: static HTML → React + TypeScript (Vite).** Why: user request for a React frontend. Kept the pipeline/scoring/Claude logic identical.
2. **Backend: JSON-writing script → FastAPI service.** Why: user request. `python -m app.pipeline` CLI/JSON fallback retained.
3. **Removed the "Drafted by Claude" UI cue.** Why: user request. (The deterministic score is still kept visually separate via the score chip + "Why this score" rationale.)

## Issues Encountered
- Pylance/TS warnings for missing `dotenv`/React types before dependency install — expected, resolved after `pip install` / `npm install`. No code issues.

## Tests Written
| Test File | Tests | Coverage |
|---|---|---|
| `backend/tests/test_detect.py` | 5 | Move detection, normalization, empty/same employer |
| `backend/tests/test_scoring.py` | 5 | High/low fit buckets, buying-signal contribution, missing fields, churn constant |

## Next Steps
- [ ] (Live) Verify Crustdata endpoint paths/params in `crustdata_client.py`, add real champions to `champions.json`, set keys + `WARMPATH_MOCK=0`.
- [ ] Record the 2–3 min walkthrough (thesis → move detected → dual cards → generalize).
- [ ] Optional: `/code-review` before any commit.

---

## Post-Phase-1 Additions

Everything below happened after the report above was written. It supersedes the "Next Steps" list — the live endpoints were verified, real champions were added, and the app grew well past the original single-file-digest scope.

### Live API verification
- All four Crustdata endpoints (`person/enrich`, `company/enrich`, `job/search`, `web/search/live`) verified against the real API and normalizers corrected to match actual response shapes (the original `crustdata_client.py` paths were placeholders — e.g. jobs turned out to live at `POST /job/search`, not the guessed `/data_lab/*` path).
- Claude integration debugged against two real issues: a `ThinkingBlock` parsing bug (extended thinking returns non-text blocks first) and JSON truncation from a too-small `max_tokens` combined with default adaptive thinking — fixed by disabling thinking (`thinking: {"type": "disabled"}`) and raising `max_tokens` for this short, format-constrained drafting task.
- Claude failures in live mode now **raise** rather than silently substituting the templated mock draft — a live run either shows a real Claude-authored insight or drops the champion for that run with a logged error, never a fabricated draft dressed up as real.

### Multi-page app + streaming pipeline
- Added `react-router-dom` with three routes: **Briefing** (compact clickable move cards → detail modal), **Activity** (sortable table + full run log), **Runs** (history of every past run).
- The pipeline now streams over **Server-Sent Events** (`GET /api/stream`) instead of a single blocking response — the UI shows live per-champion progress and log lines as the run happens.
- **Mid-run abort**: closing the SSE connection stops the generator at its next yield boundary; an aborted run is never saved to history.
- The run monitor is a **non-blocking floating panel** (not a full-screen modal) — you can navigate the app and browse past runs while a pipeline is actively running.

### Persistent run history
- `backend/app/store.py` saves every completed run as a numbered, timestamped JSON file under `backend/runs/`. The Runs page lists all of them; clicking one loads it with **zero API calls** — the pipeline only executes on an explicit "+ New run" (or the very first load with no history yet).

### Multi-watchlist support
- `backend/app/watchlists.py` auto-discovers any `champions*.json` dropped into `backend/data/` — no code change needed to add a new watchlist. The masthead dropdown lists them with live champion counts.
- Two new watchlists were built from **real Crustdata data**, not recalled/guessed names: `champions.crustdata-gtm.json` (GTM/growth/data-tooling leaders — Crustdata's actual ICP) and `champions.crustdata-enterprise.json` (champions who sat at large enterprise accounts — Google, Meta, Deloitte, Microsoft, Amazon). Several entries in each were found via `POST /person/search` (filtering by current-employer + title) rather than guessed from training-data memory and merely checked against the API — see `docs/watchlist-data-methods.md` for the full methodology, including the honest caveat that this discovery process has no visibility into *when* a detected move actually happened (no recency signal, unlike a real Watcher push).

### Deployment
- Single `Dockerfile` (multi-stage: Node builds the React bundle, Python/FastAPI serves both the built UI and the API from one container, one port). Verified building and running locally with `docker build` / `docker run`.

### Scoring refinement
- Added a "well-funded" signal (`funding_total_usd ≥ $50M`) to the scoring model — the original funding-stage-only check under-scored well-funded, later-stage companies (Stripe, Rippling, Figma) that don't carry an early-stage-round label.
