"""Crustdata API wrapper (verified live against api-version 2025-11-01).

Mock branch returns fixtures; live branch calls the real API. Every endpoint
path + the fields we request are isolated as module constants so they are easy
to audit. Normalizers convert the live payloads into the same shape the mock
fixtures use, so the rest of the pipeline is identical in both modes.

Verified endpoints:
  person  : GET  /screener/person/enrich?linkedin_profile_url=...
  company : GET  /screener/company?company_name=...&fields=...
  jobs    : POST /job/search           (filter company.basic_info.company_id)
  web     : POST /web/search/live       ({"query": ...})
"""
from __future__ import annotations

import logging

import requests

from . import config, mock_data

log = logging.getLogger("warmpath")


class CrustdataError(RuntimeError):
    pass


PERSON_ENRICH_PATH = "/screener/person/enrich"
COMPANY_ENRICH_PATH = "/screener/company"
JOB_SEARCH_PATH = "/job/search"
WEB_SEARCH_PATH = "/web/search/live"

# Dot-path fields requested from company enrich (firmographics for ICP fit).
COMPANY_FIELDS = ",".join(
    [
        "headcount.linkedin_headcount",
        "headcount.linkedin_headcount_total_growth_percent",
        "funding_and_investment.last_funding_round_type",
        "funding_and_investment.crunchbase_total_investment_usd",
        "taxonomy.linkedin_industries",
    ]
)

# Only pull the job fields we render — keeps the payload small and fast.
JOB_FIELDS = ["job_details.title", "company.basic_info.name", "metadata.date_added"]
JOB_SAMPLE_LIMIT = 5


def _get(path: str, params: dict) -> dict | list:
    resp = requests.get(
        f"{config.BASE_URL}{path}",
        headers=config.HEADERS,
        params=params,
        timeout=config.REQUEST_TIMEOUT,
    )
    if resp.status_code != 200:
        raise CrustdataError(f"GET {path} -> {resp.status_code}: {resp.text[:200]}")
    return resp.json()


def _post(path: str, body: dict) -> dict:
    resp = requests.post(
        f"{config.BASE_URL}{path}",
        headers=config.HEADERS,
        json=body,
        timeout=config.REQUEST_TIMEOUT,
    )
    if resp.status_code != 200:
        raise CrustdataError(f"POST {path} -> {resp.status_code}: {resp.text[:200]}")
    return resp.json()


def _one(payload: dict | list) -> dict:
    """Crustdata screener endpoints return a single-element list."""
    if isinstance(payload, list):
        return payload[0] if payload else {}
    return payload


# --- public API ---------------------------------------------------------------

def person_enrich(linkedin_url: str) -> dict:
    if config.MOCK_MODE:
        return mock_data.person(linkedin_url)
    return _normalize_person(_get(PERSON_ENRICH_PATH, {"linkedin_profile_url": linkedin_url}))


def company_enrich(company_name: str) -> dict:
    if config.MOCK_MODE:
        return mock_data.company(company_name)
    raw = _get(COMPANY_ENRICH_PATH, {"company_name": company_name, "fields": COMPANY_FIELDS})
    return _normalize_company(raw)


def job_search(company_id) -> dict:
    if config.MOCK_MODE:
        return mock_data.jobs(company_id)
    if company_id is None:
        return {"open_roles": [], "count": 0}
    body = {
        "filters": {
            "op": "and",
            "conditions": [
                {"field": "company.basic_info.company_id", "type": "=", "value": company_id}
            ],
        },
        "fields": JOB_FIELDS,
        "sorts": [{"field": "metadata.date_added", "order": "desc"}],
        "limit": JOB_SAMPLE_LIMIT,
    }
    return _normalize_jobs(_post(JOB_SEARCH_PATH, body))


def web_search(query: str) -> dict:
    if config.MOCK_MODE:
        return mock_data.web(query)
    return _normalize_web(_post(WEB_SEARCH_PATH, {"query": query}))


# --- live normalizers ---------------------------------------------------------

def _normalize_person(payload: dict | list) -> dict:
    p = _one(payload)
    current = p.get("current_employers") or []
    employer = current[0].get("employer_name", "") if current else ""
    return {
        "current_employer": employer,
        "name": p.get("name", ""),
        "title": p.get("title") or p.get("headline", ""),
    }


def _prettify_stage(stage: str | None) -> str | None:
    if not stage:
        return None
    return stage.replace("_", " ").title().replace("Series ", "Series ")


def _normalize_company(payload: dict | list) -> dict:
    c = _one(payload)
    headcount_obj = c.get("headcount") or {}
    growth = (headcount_obj.get("linkedin_headcount_total_growth_percent") or {}).get("yoy")
    funding = c.get("funding_and_investment") or {}
    industries = (c.get("taxonomy") or {}).get("linkedin_industries") or []
    return {
        "company_id": c.get("company_id"),
        "headcount": headcount_obj.get("linkedin_headcount"),
        "funding_stage": _prettify_stage(funding.get("last_funding_round_type")),
        "funding_recent": False,  # no reliable recency field; scoring uses stage/total
        "funding_total_usd": funding.get("crunchbase_total_investment_usd"),
        "industry": industries[0] if industries else None,
        "headcount_growth_pct": round(growth) if isinstance(growth, (int, float)) else None,
    }


def _normalize_jobs(payload: dict) -> dict:
    listings = payload.get("job_listings") or []
    roles = [
        (j.get("job_details") or {}).get("title")
        for j in listings
        if (j.get("job_details") or {}).get("title")
    ]
    # total_count reflects all matches; roles is just the sampled page.
    count = payload.get("total_count")
    if count is None:
        count = len(roles)
    return {"open_roles": roles, "count": count}


def _normalize_web(payload: dict) -> dict:
    results = payload.get("results") or []
    fact = None
    for r in results:
        snippet = r.get("snippet")
        if snippet:
            fact = snippet
            break
    return {"fact": fact}