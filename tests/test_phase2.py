"""Five conversation flows."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from langgraph.types import Command

from matching_agent import build_graph

def start(query="Find me candidates with React and 3+ years experience"):
    graph, config = build_graph(), {"configurable": {"thread_id": "t"}}
    first = graph.invoke({"jd": query}, config)
    return first, lambda text: graph.invoke(Command(resume=text), config)

def test_natural_language_search():
    first, _ = start()
    assert first["requirements"] == {"must_have": ["React"], "nice_to_have": [], "min_years": 3}
    assert len(first["shortlist"]) == 10

def test_compare_top_three():
    first, send = start()
    reply = send("Compare the top 3 matches side by side")["reply"]
    assert all(c["name"] in reply for c in first["shortlist"][:3])

def test_why_one_ranks_higher():
    first, send = start()
    a, b = first["shortlist"][0], first["shortlist"][-1]
    reply = send(f"Why did {a['name']} rank higher than {b['name']}?")["reply"]
    assert reply.startswith(f"#1 {a['name']}") and b["name"] in reply

def test_refine_explains_changes():
    _, send = start()
    result = send("drop React and add Python")
    assert result["requirements"]["must_have"] == ["Python"]
    assert "What changed:" in result["reply"]

def test_interview_questions_then_done():
    first, send = start()
    reply = send("interview questions for #2")["reply"]
    assert first["shortlist"][1]["name"] in reply
    assert "__interrupt__" not in send("done")
