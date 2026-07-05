"""Deterministic scoring. No LLM, no I/O, no randomness — pure and testable.

This is the layer that stays in code so the score is defensible: you can point
at exactly why a company is an 82. Claude never assigns this number.
"""
from __future__ import annotations

from .models import CompanyIntel, Score

# ICP thresholds
IDEAL_HEADCOUNT_MIN = 50
IDEAL_HEADCOUNT_MAX = 1500
SMALL_HEADCOUNT_MAX = 20
STRONG_GROWTH_PCT = 15
EARLY_FUNDING_STAGES = {"seed", "series a", "series b"}
WELL_FUNDED_USD = 50_000_000  # total raised that signals real budget to buy

# Component weights (sum to 100 when everything fires)
FIT_SIZE = 30
FIT_FUNDING = 25
FIT_GROWTH = 20
SIGNAL_HIRING = 25

# Bucket thresholds
PRIORITIZE_MIN = 70
CONSIDER_MIN = 40

CHURN_RISK = "HIGH"


def score_fit(intel: CompanyIntel) -> Score:
    value = 0
    reasons: list[str] = []

    hc = intel.headcount
    if hc is not None and IDEAL_HEADCOUNT_MIN <= hc <= IDEAL_HEADCOUNT_MAX:
        value += FIT_SIZE
        reasons.append(
            f"Headcount {hc} is in the ICP sweet spot "
            f"({IDEAL_HEADCOUNT_MIN}-{IDEAL_HEADCOUNT_MAX})."
        )
    elif hc is not None and hc <= SMALL_HEADCOUNT_MAX:
        reasons.append(f"Headcount {hc} is below the ICP floor — likely too early.")
    elif hc is not None:
        value += FIT_SIZE // 2
        reasons.append(f"Headcount {hc} is workable but outside the sweet spot.")

    well_funded = (intel.funding_total_usd or 0) >= WELL_FUNDED_USD
    funded = (
        intel.funding_recent
        or (intel.funding_stage or "").lower() in EARLY_FUNDING_STAGES
        or well_funded
    )
    if funded:
        value += FIT_FUNDING
        if well_funded:
            raised = f"${intel.funding_total_usd / 1_000_000:.0f}M raised"
            reasons.append(f"Well funded ({raised}) — budget available.")
        else:
            reasons.append(
                f"Recently funded ({intel.funding_stage or 'stage n/a'}) — budget available."
            )

    if intel.headcount_growth_pct is not None and intel.headcount_growth_pct >= STRONG_GROWTH_PCT:
        value += FIT_GROWTH
        reasons.append(f"Growing headcount +{intel.headcount_growth_pct}% — expanding.")

    if intel.is_hiring:
        value += SIGNAL_HIRING
        reasons.append(
            f"Actively hiring ({intel.open_roles_count} open roles) — a buying signal."
        )
    else:
        reasons.append("No open roles found — weaker buying signal.")

    value = max(0, min(100, value))
    bucket = (
        "PRIORITIZE" if value >= PRIORITIZE_MIN
        else "CONSIDER" if value >= CONSIDER_MIN
        else "NOTE"
    )
    return Score(value=value, bucket=bucket, reasons=tuple(reasons))


def churn_risk() -> str:
    """A departed champion is always a high churn risk at the old account."""
    return CHURN_RISK