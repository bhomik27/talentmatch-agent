import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from test_phase2 import start

from screening import recommend

def test_screening_rounds():
    first, send = start()
    result = send("screen the candidates and recommend who to hire")
    assert len(result["ranking"]) == 100 and len(result["decisions"]) == 10
    assert {p["candidate_id"] for p in result["decisions"]} == {
        c["candidate_id"] for c in first["shortlist"]}
    for p in result["decisions"]:
        assert p["decision"] == "NO-HIRE" or p["meets_all"]

def test_report_for_one_candidate():
    first, send = start()
    reply = send("report for #1")["reply"]
    assert first["shortlist"][0]["name"] in reply and "Strengths" in reply and "Gaps" in reply

def test_borderline_gets_suggestions():
    person = {"meets_all": False, "evidence": 0.5, "missing": ["AWS"], "years": 3}
    out = recommend(person, {"min_years": 3})
    assert out["borderline"] and out["suggestions"]
