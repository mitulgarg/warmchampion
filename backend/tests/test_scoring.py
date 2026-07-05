from app.models import CompanyIntel
from app.scoring import churn_risk, score_fit


def _intel(**overrides) -> CompanyIntel:
    base = dict(
        name="Northwind Labs",
        headcount=420,
        funding_stage="Series B",
        funding_recent=True,
        funding_total_usd=None,
        industry="Data Infrastructure",
        headcount_growth_pct=38,
        is_hiring=True,
        open_roles=("Senior Data Engineer", "Analytics Lead"),
        open_roles_count=2,
        web_fact="Raised a Series B last month.",
    )
    base.update(overrides)
    return CompanyIntel(**base)


def test_high_fit_hiring_company_is_prioritized():
    score = score_fit(_intel())
    assert score.value >= 70
    assert score.bucket == "PRIORITIZE"


def test_low_fit_company_is_note():
    score = score_fit(
        _intel(
            headcount=8,
            funding_stage="Bootstrapped",
            funding_recent=False,
            headcount_growth_pct=0,
            is_hiring=False,
            open_roles=(),
            open_roles_count=0,
        )
    )
    assert score.value < 40
    assert score.bucket == "NOTE"


def test_hiring_adds_buying_signal():
    hiring = score_fit(_intel())
    not_hiring = score_fit(_intel(is_hiring=False, open_roles=()))
    assert hiring.value > not_hiring.value


def test_missing_fields_do_not_crash():
    score = score_fit(
        _intel(headcount=None, funding_stage=None, headcount_growth_pct=None)
    )
    assert 0 <= score.value <= 100


def test_churn_risk_is_constant_high():
    assert churn_risk() == "HIGH"