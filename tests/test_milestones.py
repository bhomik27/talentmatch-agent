import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import pytest

import agent_tools
import llm
import rag_tool
from matching_agent import classify

def test_model_cannot_read_secrets_or_overwrite_code():
    with pytest.raises(ValueError):
        agent_tools.FUNCTIONS["read_file"](".env")
    with pytest.raises(ValueError):
        agent_tools.FUNCTIONS["write_file"]("matching_agent.py", "x")

def test_tool_calling_loop(monkeypatch):
    replies = iter([
        {"role": "assistant", "tool_calls": [{"id": "1", "function": {
            "name": "search_in_files",
            "arguments": '{"folder": "data/resumes", "keyword": "Kubernetes"}'}}]},
        {"role": "assistant", "content": "Found some."}])
    monkeypatch.setattr(llm, "chat", lambda messages, tools: next(replies))
    out = agent_tools.run_tools("which resumes mention Kubernetes?")
    assert "Found some." in out and "search_in_files" in out

def test_file_questions_are_routed():
    assert classify("which resumes mention Kubernetes?") == "files"
    assert classify("add AWS") == "refine"

def test_milestone2_search(monkeypatch):
    pytest.importorskip("chromadb")
    monkeypatch.setenv("EMBED_BACKEND", "m2")
    monkeypatch.setenv("EMBEDDER", "lsa")  # offline stand-in, so tests download nothing
    hits = rag_tool.milestone2_search("React TypeScript", "data/resumes", 100)
    assert hits and len(hits) == 100
