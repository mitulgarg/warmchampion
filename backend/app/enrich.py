"""Gather the intelligence used to score an expansion opportunity.

Company firmographics (ICP fit) + open roles (buying signal) + one fresh web
fact (personalization). Degrades gracefully when a signal is missing.
"""
from __future__ import annotations

import logging

from . import crustdata_client as api
from .models import CompanyIntel

log = logging.getLogger("warmpath")


def build_intel(new_employer: str) -> CompanyIntel:
    company = api.company_enrich(new_employer)
    # job/search filters by the crustdata company_id returned from enrich.
    jobs = api.job_search(company.get("company_id"))
    web = api.web_search(f"{new_employer} funding OR launch OR news 2026")

    open_roles = tuple(jobs.get("open_roles", []))
    open_roles_count = int(jobs.get("count") or 0)
    return CompanyIntel(
        name=new_employer,
        headcount=company.get("headcount"),
        funding_stage=company.get("funding_stage"),
        funding_recent=bool(company.get("funding_recent")),
        funding_total_usd=company.get("funding_total_usd"),
        industry=company.get("industry"),
        headcount_growth_pct=company.get("headcount_growth_pct"),
        is_hiring=open_roles_count > 0,
        open_roles=open_roles,
        open_roles_count=open_roles_count,
        web_fact=web.get("fact"),
    )