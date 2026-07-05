# Plan: Warm Path — Champion-Move Intelligence Engine (Phase 1)

> **ARCHITECTURE UPDATE (during implementation):** Frontend is now a **React + TypeScript (Vite)** app, not a static HTML file; backend is a **FastAPI** service, not a script that only writes JSON. The pipeline modules move under `backend/app/`; the pipeline still writes `output/digest.json` (CLI/record fallback) AND is served via `GET /api/digest`. React fetches from FastAPI (Vite dev proxy). All pipeline/scoring/Claude logic is unchanged from the tasks below.

> **SUPERSEDED — this plan captures Phase-1 scope only.** Substantial work landed after this plan closed: SSE-streamed pipeline runs with live logs and mid-run abort, persistent run history (`backend/app/store.py`), an auto-discovered multi-watchlist dropdown (`backend/app/watchlists.py`) backed by real Crustdata `person/search` discovery, a non-blocking floating run monitor, and a single-container Docker deploy. See `.claude/PRPs/reports/warm-path-report.md` for the full account and `docs/watchlist-data-methods.md` for how the watchlists were sourced.

## Summary
A Python pipeline that detects when a customer's champion changes companies (via a person/enrich diff against a stored last-known employer — the Watcher stand-in), then fires two insights from that one event: a churn alert at the old company and a deterministically-scored, ranked expansion opportunity at the new one. Scoring lives in code; Claude only explains the score and drafts both messages. Output is JSON, rendered by a single-file styled HTML digest with two cards per move.

## User Story
As a customer-success owner with a book of business, I want one champion-departure event turned into two ready-to-act, self-justifying insights, so that I can protect the at-risk renewal and work the warm expansion without mining a dashboard.

## Problem → Solution
Champion job-changes are detectable in the data but nobody acts (high-noise tools get abandoned) → a low-noise, push-first briefing that pairs each detected move with a scored churn alert + ranked expansion, each citing concrete signals and shipping a drafted message.

## Metadata
- **Complexity**: Medium (greenfield, ~12 source files, clear boundaries, one external API family + Claude)
- **Source PRD**: `.claude/prds/warm-path.prd.md`
- **PRD Phase**: Milestones 1–6 (whole Phase 1 slice)
- **Estimated Files**: ~15 (src modules, tests, data, digest, config)

---

## UX Design

### Before
```
┌───────────────────────────────────────────────┐
│  Champion silently leaves Company A.           │
│  CS team notices weeks later (renewal slips).  │
│  Nobody connects it to a warm shot at Co B.    │
│  Existing tools: 40 "at-risk" rows → ignored.  │
└───────────────────────────────────────────────┘
```

### After
```
┌───────────────────────────────────────────────┐
│  Warm Path daily digest                        │
│  ── Move detected: Jane Doe · Co A → Co B ──   │
│  ┌── CHURN ALERT (Co A) ─────────────────────┐ │
│  │ Advocate lost · renewal risk HIGH         │ │
│  │ Why it matters · recommended action       │ │
│  │ [draft internal note — Claude]            │ │
│  └───────────────────────────────────────────┘ │
│  ┌── RANKED EXPANSION (Co B) ── PRIORITIZE ──┐ │
│  │ Fit score 82/100 · actively hiring ✓      │ │
│  │ Fresh context: raised Series B last month │ │
│  │ [warm outreach draft — Claude]            │ │
│  └───────────────────────────────────────────┘ │
└───────────────────────────────────────────────┘
```

### Interaction Changes
| Touchpoint | Before | After | Notes |
|---|---|---|---|
| Detection | Manual / never | Automatic enrich-diff | Watcher stand-in |
| Triage | 40-row list | 2 cards per move, ranked | Push-first, low-noise |
| Action | Write from scratch | Edit a Claude draft | Score stays in code |

---

## Mandatory Reading
Greenfield — nothing to read in-repo. External contracts below are the load-bearing context.

## External Documentation
| Topic | Source | Key Takeaway |
|---|---|---|
| Crustdata auth | Brief | Header `Authorization: Bearer <key>` **and** `x-api-version: 2025-11-01` on every call |
| Crustdata endpoints | Brief / live docs | Logical endpoints: `person/enrich`, `company/enrich`, `job/search`, `web/search/live`. **GOTCHA: exact URL paths must be verified live** — build client so base URL + path are single constants, easy to flip. |
| Anthropic SDK | `claude-api` skill / SDK | `from anthropic import Anthropic`; `client.messages.create(model=..., max_tokens=..., messages=[...])`. Default model `claude-sonnet-5` (plenty for drafting; configurable). Parse JSON from `resp.content[0].text`. |
| JSON-only LLM output | SDK best practice | Instruct "return ONLY JSON, no preamble"; still wrap parse in try/except and strip markdown fences. |

---

## Patterns to Mirror
Greenfield — this plan *establishes* the conventions. Follow these exactly across all files.

### NAMING_CONVENTION
```python
# Modules: snake_case.py  ·  Functions: snake_case  ·  Classes/dataclasses: PascalCase
# Constants: UPPER_SNAKE_CASE  ·  one responsibility per module, <200 lines each
@dataclass(frozen=True)   # immutability: never mutate; build new objects (ECC coding-style)
class Champion:
    name: str
    linkedin_url: str
    last_known_employer: str
    customer_account: str
```

### ERROR_HANDLING
```python
# Boundary validation + explicit failure, never silent swallow (ECC coding-style)
class CrustdataError(RuntimeError):
    pass

def _request(path: str, params: dict) -> dict:
    resp = requests.get(f"{BASE_URL}{path}", headers=HEADERS, params=params, timeout=30)
    if resp.status_code != 200:
        raise CrustdataError(f"{path} -> {resp.status_code}: {resp.text[:200]}")
    return resp.json()
```

### LOGGING_PATTERN
```python
import logging
log = logging.getLogger("warmpath")
log.info("move detected: %s  %s -> %s", champ.name, champ.last_known_employer, current)
```

### CONFIG_PATTERN
```python
# src/config.py — env at boundary, fail fast if live mode lacks keys
from dotenv import load_dotenv
load_dotenv()
CRUSTDATA_API_KEY = os.getenv("CRUSTDATA_API_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
MOCK_MODE = os.getenv("WARMPATH_MOCK", "1") == "1"   # default mock so it runs with no keys
```

### DETERMINISTIC_SCORE_PATTERN
```python
# scoring.py — pure functions, no LLM, no I/O. Named thresholds, not magic numbers.
IDEAL_HEADCOUNT_MIN, IDEAL_HEADCOUNT_MAX = 50, 1500
def score_fit(intel: CompanyIntel) -> Score: ...   # returns 0-100 + bucket + reasons[]
```

### TEST_STRUCTURE
```python
# tests/ — AAA pattern, deterministic units only (detect + scoring). No live API in tests.
def test_detects_move_when_employer_differs():
    champ = Champion(..., last_known_employer="Co A")
    assert detect_move(champ, current_employer="Co B").moved is True
```

---

## Files to Change
| File | Action | Justification |
|---|---|---|
| `requirements.txt` | CREATE | `requests`, `python-dotenv`, `anthropic` |
| `.env.example` | CREATE | Documents `CRUSTDATA_API_KEY`, `ANTHROPIC_API_KEY`, `WARMPATH_MOCK` |
| `.gitignore` | CREATE | `.env`, `__pycache__`, `output/` |
| `README.md` | CREATE | Thesis, run instructions, mock vs live, honest trigger framing |
| `data/champions.json` | CREATE | Seed watchlist: 2–3 real champions + last-known employer + account |
| `src/config.py` | CREATE | Env loading, headers, base URL, mock flag, model name |
| `src/models.py` | CREATE | Frozen dataclasses: Champion, Move, CompanyIntel, Score, Insight, DigestEntry |
| `src/crustdata_client.py` | CREATE | `person_enrich`, `company_enrich`, `job_search`, `web_search` + mock branch |
| `src/mock_data.py` | CREATE | Realistic fixtures so pipeline + digest render with no keys |
| `src/detect.py` | CREATE | `detect_move(champion, current_employer) -> Move` (Watcher stand-in) |
| `src/enrich.py` | CREATE | Gather CompanyIntel: company + hiring flag + one web fact |
| `src/scoring.py` | CREATE | Deterministic fit + buying-signal + rank; churn auto-HIGH |
| `src/claude_layer.py` | CREATE | Explain score + draft both messages → JSON. Never scores. |
| `src/pipeline.py` | CREATE | Orchestrate end-to-end → write `output/digest.json` |
| `digest.html` | CREATE | Single-file styled page; loads `output/digest.json`; two cards/move |
| `tests/test_detect.py` | CREATE | Move detection units |
| `tests/test_scoring.py` | CREATE | Deterministic scoring units |

## NOT Building
- Live Watcher / webhooks — simulated via enrich-diff; stated verbally.
- Phase 2 Posts-API network warm paths.
- Any server, routing, DB, auth, multi-customer, or feedback loop.
- LLM-assigned scores — score is computed in code and passed *into* the prompt.

---

## Step-by-Step Tasks

### Task 1: Scaffold + config
- **ACTION**: Create `requirements.txt`, `.env.example`, `.gitignore`, `src/config.py`, package `__init__.py`.
- **IMPLEMENT**: Config loads env via dotenv; `HEADERS = {"Authorization": f"Bearer {KEY}", "x-api-version": "2025-11-01"}`; `BASE_URL = "https://api.crustdata.com"`; `MOCK_MODE`, `CLAUDE_MODEL = "claude-sonnet-5"`.
- **MIRROR**: CONFIG_PATTERN.
- **GOTCHA**: Default `WARMPATH_MOCK=1` so `python -m src.pipeline` runs with zero keys.
- **VALIDATE**: `python -c "import src.config"` prints no error.

### Task 2: Models
- **ACTION**: Create `src/models.py` with frozen dataclasses.
- **IMPLEMENT**: `Champion`, `Move(champion, old_employer, new_employer, moved: bool)`, `CompanyIntel(name, headcount, funding, industry, growth, is_hiring, open_roles, web_fact)`, `Score(value: int, bucket: str, reasons: list[str])`, `Insight(churn: dict, expansion: dict)`, `DigestEntry`.
- **MIRROR**: NAMING_CONVENTION.
- **VALIDATE**: Import + instantiate one of each in a REPL line.

### Task 3: Crustdata client (live + mock)
- **ACTION**: Create `src/crustdata_client.py` and `src/mock_data.py`.
- **IMPLEMENT**: Four functions `person_enrich(linkedin_url)`, `company_enrich(company)`, `job_search(company)`, `web_search(query)`. Each: if `MOCK_MODE` return fixture; else `_request(path, params)`. Keep each endpoint path a single module constant with a `# TODO verify path live` comment.
- **MIRROR**: ERROR_HANDLING.
- **GOTCHA**: Exact Crustdata paths/param names are unverified — isolate them so a one-line edit fixes each once keys arrive.
- **VALIDATE**: In mock mode, each returns a well-formed dict.

### Task 4: Detection (Watcher stand-in)
- **ACTION**: Create `src/detect.py`.
- **IMPLEMENT**: `current_employer_of(person_payload) -> str`; `detect_move(champion, current_employer) -> Move` — `moved = normalize(current) != normalize(last_known)`.
- **GOTCHA**: Normalize casing/whitespace/"Inc."/"Ltd" so trivial string diffs don't false-positive.
- **VALIDATE**: `tests/test_detect.py` green.

### Task 5: Enrichment
- **ACTION**: Create `src/enrich.py`.
- **IMPLEMENT**: `build_intel(new_employer) -> CompanyIntel` — company_enrich → size/funding/industry/growth; job_search → `is_hiring` + `open_roles` count; web_search → first citable `web_fact`. Degrade gracefully: missing web_fact → `None` (digest omits the line).
- **MIRROR**: ERROR_HANDLING.
- **VALIDATE**: Mock run yields a populated CompanyIntel.

### Task 6: Deterministic scoring
- **ACTION**: Create `src/scoring.py`.
- **IMPLEMENT**: `score_fit(intel) -> Score`: additive components — headcount in `[IDEAL_HEADCOUNT_MIN, MAX]` (+), recent/strong funding (+), positive growth (+), `is_hiring` buying-signal (+). Clamp 0–100; bucket `PRIORITIZE`(≥70)/`CONSIDER`(40–69)/`NOTE`(<40); collect human `reasons`. `churn_risk()` returns constant HIGH.
- **MIRROR**: DETERMINISTIC_SCORE_PATTERN.
- **GOTCHA**: No LLM, no I/O, no randomness — pure and testable. Named constants only.
- **VALIDATE**: `tests/test_scoring.py` covers high-fit, low-fit, hiring vs not.

### Task 7: Claude layer (explain + draft, never score)
- **ACTION**: Create `src/claude_layer.py`.
- **IMPLEMENT**: `explain_and_draft(event: dict) -> dict`. Build the exact prompt from the PRD (returns JSON with `churn_alert` and `expansion_opportunity`; "Do NOT assign a score — the score is provided"). Pass score/hiring flag/web fact *in* the event. Parse response, stripping ``` fences; on parse failure raise `ClaudeError`. Mock mode returns a canned-but-realistic dict so the digest renders offline.
- **IMPORTS**: `from anthropic import Anthropic`.
- **GOTCHA**: Force JSON-only; never let the model see a request to score.
- **VALIDATE**: Mock returns dict with both keys and all sub-fields.

### Task 8: Pipeline orchestration
- **ACTION**: Create `src/pipeline.py` with `main()`.
- **IMPLEMENT**: Load `data/champions.json` → for each: person_enrich → detect_move → if moved: build_intel → score_fit → assemble event → explain_and_draft → append DigestEntry. Write `output/digest.json` (list of entries + `generated_at`). Log each stage.
- **MIRROR**: LOGGING_PATTERN.
- **VALIDATE**: `python -m src.pipeline` writes valid JSON with ≥2 entries in mock mode.

### Task 9: Digest page
- **ACTION**: Create `digest.html` (single file, inline CSS/JS, no external requests).
- **IMPLEMENT**: `fetch('output/digest.json')` → render per entry a move header + two cards (Churn Alert / Ranked Expansion). Score shown as a distinct chip; a small "✨ drafted by Claude" cue on message blocks kept visually separate from the score. Restrained palette, one accent for `PRIORITIZE`, clear hierarchy, calm briefing feel (ECC design-quality: hierarchy, rhythm, semantic color, designed states).
- **GOTCHA**: `fetch` of a local file needs a server; document `python -m http.server` OR inline the JSON via a tiny build step. Prefer: pipeline also writes `digest_data.js` (`window.DIGEST=...`) so `digest.html` opens by double-click with no server.
- **VALIDATE**: Open in browser → two cards per move, styled, no console errors.

### Task 10: README + end-to-end
- **ACTION**: Create `README.md`; run full pipeline; open digest.
- **IMPLEMENT**: Thesis paragraph, run steps (mock + live), the honest trigger framing verbatim, "LLM explains, doesn't decide" note.
- **VALIDATE**: Fresh-clone mental test — `pip install -r requirements.txt && python -m src.pipeline && open digest.html` produces the demo with no keys.

---

## Testing Strategy
### Unit Tests
| Test | Input | Expected | Edge? |
|---|---|---|---|
| detect move on differing employer | last="Co A", current="Co B" | moved=True | — |
| no move on same employer (normalized) | "Acme Inc." vs "acme inc" | moved=False | ✓ |
| score high-fit hiring company | ideal size + funded + hiring | value≥70, PRIORITIZE | — |
| score low-fit company | tiny + no funding + not hiring | value<40, NOTE | ✓ |
| churn risk constant | any | HIGH | — |

### Edge Cases Checklist
- [ ] Champion enrich returns no employer → skip, log, don't crash
- [ ] Company enrich missing funding/growth fields → score with what's present
- [ ] web_search returns nothing → omit context line
- [ ] Claude returns non-JSON / fenced JSON → strip + parse or raise ClaudeError
- [ ] Mock mode with no keys → full run succeeds

---

## Validation Commands
### Static / deps
```bash
pip install -r requirements.txt
python -c "import src.pipeline"
```
EXPECT: no import errors

### Unit tests
```bash
python -m pytest tests/ -q
```
EXPECT: all pass

### End-to-end (mock, no keys)
```bash
WARMPATH_MOCK=1 python -m src.pipeline && ls output/digest.json
open digest.html
```
EXPECT: digest.json written; two cards per move render

### Live (when keys present)
```bash
WARMPATH_MOCK=0 CRUSTDATA_API_KEY=... ANTHROPIC_API_KEY=... python -m src.pipeline
```
EXPECT: real detection on real data (verify endpoint paths first)

### Manual
- [ ] Score visibly separate from Claude's prose
- [ ] Each expansion card cites fit + hiring + one web fact
- [ ] Churn card present for every detected move

---

## Acceptance Criteria
- [ ] `python -m src.pipeline` runs end-to-end in mock mode with no keys
- [ ] ≥2 moves produce paired churn + expansion cards
- [ ] Scoring is pure code; Claude prompt never requests a score
- [ ] Digest renders cleanly (double-click, no server) with clear hierarchy
- [ ] Unit tests pass for detect + scoring
- [ ] README states the honest Watcher framing

## Completion Checklist
- [ ] Immutable dataclasses, no mutation
- [ ] Explicit error handling, no silent swallow
- [ ] Named constants, no magic numbers in scoring
- [ ] Files <200 lines, one responsibility each
- [ ] Live endpoint paths isolated for one-line verification
- [ ] Self-contained — no questions needed during implementation

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Crustdata exact paths/params differ from assumed | High | Medium | Isolate each path as one constant + `# TODO verify`; mock mode proves the whole flow independent of live API |
| No API keys at build time | Certain (now) | Low | Mock mode is the default; live is a flag flip |
| Claude returns non-JSON | Medium | Medium | Strip fences + try/except + ClaudeError |
| Local `fetch` blocked by file:// CORS | Medium | Low | Emit `digest_data.js` (`window.DIGEST=`) so page opens with no server |
| Time overrun | Medium | High | Mock-first order: full demo renderable by Task 9 before any live wiring |

## Notes
- **Build order de-risks the demo**: everything works in mock mode by Task 9, so the recordable demo exists before touching live APIs. Live wiring (verify paths, set keys) is the last, optional polish.
- Model default `claude-sonnet-5` for drafting (fast, cheap, ample); configurable to `claude-opus-4-8` if desired. Confirm via `claude-api` skill during implementation.
- Keep the champion seed to real people whose moves you can verify, per PRD Milestone 1.

---
*Confidence: 8/10 for single-pass mock build; live-mode confidence gated on verifying Crustdata endpoint paths (isolated by design).*
