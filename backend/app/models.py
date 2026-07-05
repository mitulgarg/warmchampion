"""Immutable domain models. Never mutate — build new objects (ECC coding-style)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Champion:
    name: str
    linkedin_url: str
    last_known_employer: str
    customer_account: str


@dataclass(frozen=True)
class Move:
    champion: Champion
    old_employer: str
    new_employer: str
    moved: bool


@dataclass(frozen=True)
class CompanyIntel:
    name: str
    headcount: int | None
    funding_stage: str | None
    funding_recent: bool
    funding_total_usd: int | None
    industry: str | None
    headcount_growth_pct: int | None
    is_hiring: bool
    open_roles: tuple[str, ...]  # sampled titles for display
    open_roles_count: int  # true total across all pages
    web_fact: str | None


@dataclass(frozen=True)
class Score:
    value: int
    bucket: str  # PRIORITIZE | CONSIDER | NOTE
    reasons: tuple[str, ...]