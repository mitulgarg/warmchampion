from app.detect import current_employer_of, detect_move, normalize_company
from app.models import Champion


def _champ(last_known: str) -> Champion:
    return Champion(
        name="Test Champion",
        linkedin_url="https://linkedin.com/in/test",
        last_known_employer=last_known,
        customer_account="Test Account",
    )


def test_detects_move_when_employer_differs():
    move = detect_move(_champ("Company A"), "Company B")
    assert move.moved is True
    assert move.new_employer == "Company B"


def test_no_move_when_same_employer_normalized():
    # "Acme Inc." and "acme inc" should be treated as the same company.
    move = detect_move(_champ("Acme Inc."), "acme inc")
    assert move.moved is False


def test_no_move_when_current_employer_empty():
    move = detect_move(_champ("Company A"), "")
    assert move.moved is False


def test_normalize_strips_suffix_and_case():
    assert normalize_company("Northwind Labs, LLC") == "northwind labs"


def test_current_employer_of_reads_payload():
    assert current_employer_of({"current_employer": "Company B"}) == "Company B"
    assert current_employer_of({}) == ""