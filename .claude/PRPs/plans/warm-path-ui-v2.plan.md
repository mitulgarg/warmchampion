# Plan: Warm Path UI v2 — compact card board + activity/logs page

## Summary
Redesign the digest UI into two routed pages: a **Briefing** page with a dense, responsive grid of small champion-move cards (3–5 per row, 7–15 total) that expand into a detail modal on click, and an **Activity** page with a sortable data table of all detected events plus a pipeline-run log panel. Backend gains a richer mock seed (~10 champions) and structured run-log capture surfaced in the API payload.

## User Story
As a CS owner scanning the daily briefing, I want a compact board of many move-cards I can click to drill into, plus a data/logs view, so that I can triage a lot of signal at a glance and audit what the pipeline did.

## Problem → Solution
Two large stacked cards per move = low density, no drill-down, no audit trail → a compact clickable card grid (many cards) + a table/logs page, with full detail revealed on demand in a modal.

## Metadata
- **Complexity**: Medium (adds routing, ~7 new components, backend seed split + log capture)
- **Depends on**: completed Phase-1 build (live Crustdata integration working)
- **Estimated files**: ~18 touched/created

---

## UX Design

### Briefing page (`/`)
```
┌ Warm Path ───────────────  [Briefing] [Activity]   MOCK  Refresh ┐
│  10 moves · 3 prioritize · 4 consider · 3 note                    │
├──────────────────────────────────────────────────────────────────┤
│ ┌──────┐ ┌──────┐ ┌──────┐ ┌──────┐   ← auto-fit grid, 3–5/row    │
│ │(JW) ●│ │(RH) ●│ │(BG) ○│ │(..) ●│                               │
│ │Jeff W│ │Reid H│ │Bill G│ │ ...  │                               │
│ │Li→NPV│ │Li→GL │ │Ms→GF │ │      │                               │
│ │55 ·🔥│ │55 ·🔥│ │ 0 ·🔥│ │82 ·🔥│   score chip + risk dot        │
│ └──────┘ └──────┘ └──────┘ └──────┘                               │
│ ┌──────┐ ┌──────┐ ┌──────┐ ...                                    │
└──────────────────────────────────────────────────────────────────┘
      click any card → detail modal (churn + expansion, full)
```

**Compact card**: circular avatar (initials, tinted by bucket), champion name, `old → new` route (small), a score chip, a risk dot, and one headline signal chip (e.g. "311 hiring" or headcount). Left accent bar by bucket. Hover = lift + shadow + accent border; whole card is a button → opens detail.

**Detail modal** (portal, backdrop blur, Esc / click-out / close-button): the full dual insight — churn section (account, why, action, internal note) + expansion section (company, signals, fresh context, "why this score" reasons, action, warm-outreach draft). Reuses today's card content, restyled for the modal.

### Activity page (`/activity`)
```
┌ Activity ─────────────────────────────────────────────────┐
│  Detected events (sortable)                                │
│  Champion   From    To         Score  Bucket   Hiring  Ind │
│  Jeff W…    LinkedIn NextPlay…   55   CONSIDER  261    …   │
│  …                                                         │
├────────────────────────────────────────────────────────────┤
│  Pipeline log                                              │
│  INFO  detect   Jeff Weiner  LinkedIn → Next Play Ventures │
│  INFO  score    Next Play Ventures → 55 CONSIDER           │
│  WARN  claude   fallback (credit balance low)              │
└────────────────────────────────────────────────────────────┘
```
Sortable table (click header → sort by score/champion); log panel with level-colored rows (INFO/WARN), monospace.

### Interaction changes
| Touchpoint | Before | After |
|---|---|---|
| Density | 2 big cards / move | 1 compact card / move, 3–5 per row |
| Detail | always expanded | revealed in modal on click |
| Navigation | single page | `/` briefing + `/activity` table/logs |
| Audit | none | pipeline run log surfaced in UI |

---

## Architecture decisions
- **Routing**: add `react-router-dom` (URL-as-state per ECC patterns — `/` and `/activity` are shareable). Lightweight; ~simple two-route setup.
- **Watchlist → score → surfaced subset (core thesis)**: `champions.live.json` is the tracked reference watchlist and can be long (~12–15+ real champions). The pipeline enriches + scores **every** detected move, then **surfaces only a prioritized subset** on the Briefing board while the Activity page retains the **full** list as the audit trail.
  - Surfacing rule (DECIDED): **Top-N by score** — `SURFACE_TOP_N` (default 8). Pipeline scores all, sorts desc, marks the top N `surfaced: true`. Watchlist is ~12 real champions so the filter visibly suppresses the lowest scorers.
  - Payload marks each entry `"surfaced": true|false` so Briefing filters to `surfaced` and Activity shows all with a "logged, not surfaced" tag.
  - This is the literal embodiment of the thesis: score everything, push only the few worth acting on.
- **Live-only champions (no mock profiles)**: `data/champions.live.json` holds the real watchlist; `data/champions.mock.json` retains a tiny fixture set only as the zero-key fallback (not padding the board). `config.DATA_PATH` selects by `MOCK_MODE`.
- **Logs**: pipeline appends structured `{level, stage, message, champion, ts}` events to an in-memory list during a run and returns them in the payload as `logs` (stdout logging stays). No new stateful infra.
- **Detail reveal**: modal via `createPortal` (escapes grid stacking context), keyboard-closable — not inline expand (keeps the grid stable).

---

## Files to change

### Backend
| File | Action | Why |
|---|---|---|
| `data/champions.mock.json` | CREATE | ~10 curated champions (rich score spread) |
| `data/champions.live.json` | CREATE | move the real 3 here |
| `data/champions.json` | DELETE | replaced by mode-split files |
| `app/config.py` | UPDATE | `DATA_PATH` = mock vs live file by `MOCK_MODE` |
| `app/mock_data.py` | UPDATE | add ~7 more people/companies/jobs/web facts |
| `app/pipeline.py` | UPDATE | capture `logs` list; add to payload; add `stats` (bucket counts) |
| `tests/test_pipeline.py` | CREATE | mock run ≥7 entries; logs populated; stats correct |

### Frontend
| File | Action | Why |
|---|---|---|
| `package.json` | UPDATE | add `react-router-dom` |
| `src/main.tsx` | UPDATE | wrap in `<BrowserRouter>` |
| `src/App.tsx` | UPDATE | becomes `AppShell` with masthead + nav + `<Routes>` |
| `src/types.ts` | UPDATE | add `LogEntry`, `Stats`; extend `Digest` |
| `src/hooks/useDigest.ts` | CREATE | fetch/refresh digest, shared by both pages |
| `src/pages/BriefingPage.tsx` | CREATE | card grid + detail modal state |
| `src/pages/ActivityPage.tsx` | CREATE | table + log panel |
| `src/components/MoveCard.tsx` | CREATE | compact clickable card |
| `src/components/MoveDetailModal.tsx` | CREATE | portal modal, full dual insight |
| `src/components/Avatar.tsx` | CREATE | initials avatar tinted by bucket |
| `src/components/ActivityTable.tsx` | CREATE | sortable events table |
| `src/components/LogPanel.tsx` | CREATE | level-colored run log |
| `src/components/{ChurnCard,ExpansionCard,MoveSection}.tsx` | UPDATE/REMOVE | content folded into the modal; keep Signals/ScoreChip/DraftMessage |
| `src/styles/app.css` | UPDATE | compact-card, grid, modal, table, nav styles |

## NOT building
- Real-time streaming logs (logs are per-run snapshot).
- Server-side pagination/virtualization (7–15 rows doesn't need it).
- A third page or auth. Persisting logs across runs.
- Changing scoring, detection, or the Crustdata/Claude integration.

---

## Step-by-step tasks
1. **Seed split** — create `champions.mock.json` (~10) + `champions.live.json` (real 3); delete `champions.json`; `config.DATA_PATH` picks by mode. VALIDATE: mock run yields ~10 entries, live run yields 3.
2. **Expand mock fixtures** — add ~7 people/companies/jobs/web facts to `mock_data.py` with a spread of buckets. VALIDATE: buckets include PRIORITIZE, CONSIDER, NOTE.
3. **Log capture + surfacing** — pipeline collects `logs` + `stats`; scores every move and marks each entry `surfaced` per the configurable rule (default: PRIORITIZE+CONSIDER surfaced, NOTE suppressed). VALIDATE: `test_pipeline` asserts logs non-empty, stats sum == entries, and `surfaced` count == actionable buckets.
4. **Router + AppShell** — add react-router, `BrowserRouter`, masthead nav (`/`, `/activity`), shared `useDigest`. VALIDATE: both routes render, refresh works.
5. **Compact MoveCard + Avatar + grid** — build the small card + auto-fit grid. VALIDATE: 3–5/row responsive; hover/active states.
6. **Detail modal** — `MoveDetailModal` via portal; open on card click; Esc/click-out close; full dual insight inside. VALIDATE: keyboard-closable, content complete.
7. **Activity table + log panel** — sortable table + level-colored logs. VALIDATE: sort by score works; WARN rows visible.
8. **Restyle** — compact card, grid, modal, table, nav CSS; light+dark. VALIDATE: screenshots both pages, both breakpoints (768/1440).
9. **Verify e2e** — typecheck, build, backend tests, screenshot both pages live+mock.

---

## Testing strategy
- **Backend**: `test_pipeline` (mock) — ≥7 entries, logs populated, stats bucket counts sum to entries; existing detect/scoring tests unchanged.
- **Frontend**: `tsc -b` clean; `vite build` within budget; headless screenshots of `/` and `/activity` at 768 + 1440; verify no horizontal overflow; modal opens/closes.
- **A11y**: cards are `<button>`s; modal traps focus + Esc closes; table uses semantic `<table>`.

## Validation commands
```bash
cd backend && .venv/bin/python -m pytest -q
WARMPATH_MOCK=1 .venv/bin/python -m app.pipeline   # ~10 entries + logs
cd ../frontend && npm i && npm run build
```

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| react-router adds bundle weight | Low | Low | ~kb-scale; still within landing budget |
| Modal focus/scroll-lock fiddly | Medium | Low | Minimal portal + Esc/click-out; no heavy a11y lib |
| Mock seed feels fake | Medium | Medium | Curate names/companies + realistic web facts and a genuine score spread |
| Live mode still only 3 cards | Certain | Low | Expected — dense board is a mock-mode showcase; live stays honest (or add more real champions later) |

## Notes
- Density target: ~10 mock champions → 10 cards, `grid auto-fill minmax(240px,1fr)` → 3–5 per row by viewport. Hits the 7–15 / 3–5-per-row ask.
- Keeps the deterministic-score-separate-from-Claude principle: the modal still shows "why this score" reasons distinct from the drafted messages.

---
*Status: DRAFT plan — awaiting confirmation before implementation.*
