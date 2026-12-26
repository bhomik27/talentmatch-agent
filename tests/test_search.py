import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

import rag_tool

def test_embedding_search_and_cache(monkeypatch):
    calls = []
    def fake(texts):
        calls.append(len(texts))
        return [[float("React" in t), 1.0] for t in texts]
    monkeypatch.setenv("EMBED_BACKEND", "local")
    monkeypatch.setattr(rag_tool, "local_embed", fake)
    monkeypatch.setattr(rag_tool, "CACHE", "data/test_embeddings.json")
    try:
        first = rag_tool.rag_search("React")
        rag_tool.rag_search("React")
        assert len(first) == 100 and calls == [100, 1, 1]  # resumes embedded only once
    finally:
        (Path(__file__).parent.parent / "data/test_embeddings.json").unlink(missing_ok=True)
