# Warm Path — Champion-Move Intelligence Engine (Phase 1)

> One high-signal event, scored and explained, mapped to the CEO's "AI agents for customer success" idea.

## Problem
Customer-success teams lose renewals when their internal champion quietly leaves, and miss warm expansion when that same champion resurfaces at a new company that already trusts the product. Today the signal exists in the data but nobody acts on it: generic "at-risk" tools surface 40 accounts a human can't triage, so the team stops believing the alerts and the workflow dies. The cost is churned renewals on one side and un-worked warm pipeline on the other — both from a single unnoticed event.

## Evidence
- CEO's public post calling for "AI agents for customer success" — the framing this slice maps to directly.
- Crustdata's own stated position that the data layer is solved; the missing layer is turning a change event into a trusted, actionable insight.
- Known failure mode of existing CS-signal tools: high-volume, low-trust alerting that teams abandon. *(Assumption from category experience — not yet validated with a specific customer; would confirm via CS-team interviews.)*
- Champion job-changes are real and detectable on public data — verified by picking 2–3 real people who recently changed employers.

## Users
- **Primary**: A customer-success owner or account executive responsible for a book of business, who needs a small number of high-confidence, ready-to-act signals rather than a dashboard to mine.
- **Secondary (this deliverable)**: The Crustdata hiring team evaluating technical judgment, scoping discipline, and the ability to build the intelligence layer on top of their APIs.
- **Not for**: Teams wanting a full BI/dashboard tool, real-time production monitoring, or bulk enrichment. This is a focused push-first briefing, not an analytics surface.

## Hypothesis
We believe **turning one champion-departure event into two scored, explained, ready-to-send actions (churn alert + ranked expansion)** will **restore trust in CS-signal tooling by being low-noise and self-justifying** for **CS owners and account teams**.
We'll know we're right when **a reviewer watching the demo can, for each detected move, immediately understand why the account is at risk and why the expansion target is ranked — without reading raw API output — and the drafted messages are usable with light edits.**

## Success Metrics
| Metric | Target | How measured |
|---|---|---|
| Real moves detected end-to-end on live data | ≥ 2 of 2–3 seeded champions | Pipeline run against live Crustdata APIs |
| Insights per detected move | 2 (churn + expansion), always paired | Digest output inspection |
| Scoring is deterministic and separable from the LLM | 100% — score computed in code, LLM never assigns it | Code review of scoring module vs. Claude prompt |
| Expansion ranking cites concrete signals | ICP fit + hiring flag + one fresh web fact per card | Digest card inspection |
| Demo reads as a product, not a script | Digest renders two clean cards per move with clear hierarchy | Visual review at target breakpoints |
| Build fits the budget | Core done and recordable in 3–4 hours | Wall-clock |

## Scope
**MVP** — A Python pipeline that: (1) seeds a small champion watchlist with each champion's last-known employer; (2) re-enriches each champion live and diffs current vs. stored employer to detect a move (the Watcher stand-in); (3) on a move, enriches the new company (ICP fit), checks active hiring (buying signal), and pulls one fresh web-context fact; (4) computes a deterministic fit/priority score in code; (5) calls Claude to *explain* each insight and *draft* both messages (churn note + warm outreach) without scoring; (6) writes structured JSON; (7) renders a single-file styled HTML digest with two cards per move (Churn Alert + Ranked Expansion). Deliverable ends with a 2–3 minute screen-recorded walkthrough with the framing narration.

**Out of scope**
- Live Watcher / webhook subscription — enterprise-gated and early; simulated via enrich-diff, called out verbally as the production trigger.
- Phase 2 network warm paths (Posts API likers → ranked warm intros) — deferred; strictly additive, only after core is recorded.
- Multi-customer support, feedback loop / weight tuning, persistence beyond a seed file, auth/accounts, and any server or routing — the digest is a static page loading JSON.
- LLM-driven scoring — deliberately excluded; the score stays in code ("the LLM explains, it doesn't decide").
- Additional trigger types (funding, exec hires, portfolio changes) — named verbally as the generalization, not built.

## Delivery Milestones
<!-- Business outcomes, not engineering tasks. /plan turns each into a plan. -->
<!-- Status: pending | in-progress | complete -->

| # | Milestone | Outcome | Status | Plan |
|---|---|---|---|---|
| 1 | Live API access + real seed watchlist | 2–3 real champions stored with last-known employer; one person/enrich and one company/enrich call verified live | complete (mock) — live pending keys | `.claude/PRPs/reports/warm-path-report.md` |
| 2 | Detection + enrichment pipeline | A real employer change is detected and the new company is enriched with size/funding/hiring/web context | complete | `.claude/PRPs/reports/warm-path-report.md` |
| 3 | Deterministic scoring layer | Each move yields an in-code ICP-fit + buying-signal score and rank; churn risk auto-flagged high | complete | `.claude/PRPs/reports/warm-path-report.md` |
| 4 | Claude explain + draft layer | Per move, Claude returns explanations and both draft messages as JSON, citing only provided facts, never scoring | complete | `.claude/PRPs/reports/warm-path-report.md` |
| 5 | Digest render | React + TypeScript digest shows two clean, hierarchical cards per move; deterministic score kept visually separate | complete | `.claude/PRPs/reports/warm-path-report.md` |
| 6 | End-to-end demo | Full run is recordable; 2–3 min walkthrough with thesis + generalization framing | ready to record | `.claude/PRPs/reports/warm-path-report.md` |

## Open Questions
- [ ] Do the chosen champions' job changes resolve cleanly on live person/enrich right now, or does one need swapping? — validate via test call before building.
- [ ] Does job/search return a usable "actively hiring" signal for the new companies chosen? — validate via test call.
- [ ] Does web/search/live reliably return one fresh, citable fact (funding/launch) per company? — validate via test call; fall back to omitting the context line if noisy.
- [ ] Exact ICP-fit rule (which size/funding/growth thresholds map to high vs. low) — decide in /plan; keep transparent and defensible on camera.

## Risks
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| A seeded champion's move doesn't resolve live | Medium | High (no money-shot) | Seed 3 champions to guarantee ≥2 clean detections; verify before building |
| Time overrun eats the recording window | Medium | High | Hard critical-path rule: core recorded before any extra polish; Phase 2 untouched |
| Digest looks like a script, undersells the work | Low | Medium | Budget ~45 min for a clean, restrained card layout; hierarchy over widgets |
| LLM invents facts or drifts into scoring | Medium | High (kills the senior signal) | Prompt returns JSON, cites only passed facts, score passed in not requested; verify output |
| API rate/error during live demo | Low | Medium | Run pipeline once, persist JSON; digest loads from JSON so recording never hits live APIs |

---
*Status: DRAFT — requirements only. Implementation planning pending via /plan.*
