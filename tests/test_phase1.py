import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest
from langgraph.types import Command

import fs_tools
from matching_agent import build_graph
from requirements_tools import extract_requirements, find_skills

CFG = {"configurable": {"thread_id": "t"}}
JD = fs_tools.read_file("jds/frontend.txt")

def test_must_vs_nice():
    req = extract_requirements(JD)
    assert req == {"must_have": ["React", "TypeScript"],
                   "nice_to_have": ["GraphQL", "Next.js"], "min_years": 3}

def test_similar_names_are_not_confused():
    assert find_skills("JavaScript and PostgreSQL") == ["JavaScript", "PostgreSQL"]

def test_file_tools_stay_inside_project():
    with pytest.raises(ValueError):
        fs_tools.read_file("../../etc/passwd")

def test_pause_refine_and_finish():
    g = build_graph()
    first = g.invoke({"jd": JD}, CFG)
    assert "__interrupt__" in first and len(first["shortlist"]) == 10
    second = g.invoke(Command(resume="add AWS"), CFG)
    assert "AWS" in second["requirements"]["must_have"]
    assert second["previous_shortlist"] == first["shortlist"]
    last = g.invoke(Command(resume="done"), CFG)
    assert "__interrupt__" not in last

def test_unclear_feedback_asks_again():
    g = build_graph()
    first = g.invoke({"jd": JD}, CFG)
    again = g.invoke(Command(resume="hmm"), CFG)
    assert "__interrupt__" in again and again["requirements"] == first["requirements"]
