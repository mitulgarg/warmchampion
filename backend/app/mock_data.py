"""Realistic fixtures so the full pipeline + UI run with no API keys.

Keyed to the seed champions in data/champions.json. In live mode these are
replaced by real Crustdata responses (see crustdata_client normalizers).
"""
from __future__ import annotations

# linkedin_url -> current employer (the NEW company, after the move)
_PERSON = {
    "https://linkedin.com/in/jane-doe-sample": {
        "current_employer": "Northwind Labs",
        "name": "Jane Doe",
        "title": "VP of Data",
    },
    "https://linkedin.com/in/raj-patel-sample": {
        "current_employer": "Bootstrap Studio",
        "name": "Raj Patel",
        "title": "Head of RevOps",
    },
    "https://linkedin.com/in/maria-chen-sample": {
        "current_employer": "Vertex Cloud",
        "name": "Maria Chen",
        "title": "Director of Engineering",
    },
}

# company name -> firmographics
_COMPANY = {
    "Northwind Labs": {
        "headcount": 420,
        "funding_stage": "Series B",
        "funding_recent": True,
        "industry": "Data Infrastructure",
        "headcount_growth_pct": 38,
    },
    "Bootstrap Studio": {
        "headcount": 9,
        "funding_stage": "Bootstrapped",
        "funding_recent": False,
        "industry": "Design Agency",
        "headcount_growth_pct": 0,
    },
    "Vertex Cloud": {
        "headcount": 880,
        "funding_stage": "Series C",
        "funding_recent": False,
        "industry": "Cloud Security",
        "headcount_growth_pct": 10,
    },
}

# company name -> open roles (drives the "actively hiring" buying signal)
_JOBS = {
    "Northwind Labs": [
        "Senior Data Engineer",
        "Analytics Lead",
        "Head of Data Platform",
    ],
    "Bootstrap Studio": [],
    "Vertex Cloud": ["Data Analyst", "Platform Engineer"],
}

# company name -> one fresh, citable web fact (None = no signal available)
_WEB = {
    "Northwind Labs": "Northwind Labs raised a $40M Series B last month to scale its data platform.",
    "Bootstrap Studio": None,
    "Vertex Cloud": "Vertex Cloud launched a new security-analytics suite in Q2 2026.",
}


def person(linkedin_url: str) -> dict:
    return _PERSON.get(linkedin_url, {"current_employer": "", "name": "Unknown", "title": ""})


def company(name: str) -> dict:
    data = _COMPANY.get(
        name,
        {
            "headcount": None,
            "funding_stage": None,
            "funding_recent": False,
            "industry": None,
            "headcount_growth_pct": None,
        },
    )
    # In mock mode the company_id is just the name, so job_search can key off it.
    return {**data, "company_id": name}


def jobs(company_id) -> dict:
    roles = _JOBS.get(company_id, [])
    return {"open_roles": roles, "count": len(roles)}


def web(query: str) -> dict:
    lowered = query.lower()
    for name, fact in _WEB.items():
        if name.lower() in lowered:
            return {"fact": fact}
    return {"fact": None}