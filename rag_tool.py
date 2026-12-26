"""Milestone 2: resume search by embeddings (local by default), with BM25 keyword fallback."""
import hashlib
import json
import math
import os
import re
import sys
from collections import Counter
from pathlib import Path

import fs_tools
import llm

CACHE = "data/embeddings.json"

def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9+#]+(?:[./][a-z0-9+#]+)*", text.lower())

def bm25_search(query: str, folder: str = "data/resumes", top_k: int = 100) -> list[dict]:
    docs = {Path(f).stem: _tokens(fs_tools.read_file(f)) for f in fs_tools.list_files(folder)}
    if not docs:
        return []
    avg = sum(map(len, docs.values())) / len(docs)
    df = Counter(t for words in docs.values() for t in set(words))
    hits = []
    for cid, words in docs.items():
        tf = Counter(words)
        score = sum(
            math.log(1 + (len(docs) - df[t] + 0.5) / (df[t] + 0.5))
            * tf[t] * 2.5 / (tf[t] + 1.5 * (0.25 + 0.75 * len(words) / avg))
            for t in set(_tokens(query)) if t in tf)
        if score > 0:
            hits.append({"candidate_id": cid, "score": round(score, 3)})
    return sorted(hits, key=lambda h: (-h["score"], h["candidate_id"]))[:top_k]

def _cosine(a: list[float], b: list[float]) -> float:
    norm = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return sum(x * y for x, y in zip(a, b)) / norm if norm else 0.0

_local_model = None

def local_embed(texts: list[str]) -> list[list[float]] | None:
    """Small embedding model that runs on your machine (downloaded once)."""
    global _local_model
    try:
        if _local_model is None:
            from model2vec import StaticModel
            _local_model = StaticModel.from_pretrained("minishlab/potion-base-8M")
        return _local_model.encode(texts).tolist()
    except Exception as error:
        print(f"[local embeddings unavailable, using keywords: {error}]", file=sys.stderr)
        return None

def semantic_search(query: str, folder: str, top_k: int) -> list[dict] | None:
    backend = os.getenv("EMBED_BACKEND", "m2")  # m2 | local | openrouter | off
    embed = {"m2": local_embed, "local": local_embed, "openrouter": llm.embed}.get(backend)
    texts = {Path(f).stem: fs_tools.read_file(f) for f in fs_tools.list_files(folder)}
    if not embed or not texts or not query:
        return None
    # Vectors are cached and rebuilt when a resume or the embedding backend changes.
    fingerprint = hashlib.sha256(json.dumps([backend, texts]).encode()).hexdigest()
    try:
        cache = json.loads(fs_tools.read_file(CACHE))
    except (FileNotFoundError, json.JSONDecodeError):
        cache = {}
    if cache.get("fingerprint") != fingerprint:
        vectors = embed(list(texts.values()))
        if not vectors or len(vectors) != len(texts):
            return None
        cache = {"fingerprint": fingerprint, "vectors": dict(zip(texts, vectors))}
        fs_tools.write_file(CACHE, json.dumps(cache))
    query_vector = embed([query])
    if not query_vector:
        return None
    hits = [{"candidate_id": cid, "score": round(_cosine(query_vector[0], v), 3)}
            for cid, v in cache["vectors"].items()]
    return sorted(hits, key=lambda h: (-h["score"], h["candidate_id"]))[:top_k]

_m2_index = (None, None)  # (fingerprint, index)

def milestone2_search(query: str, folder: str, top_k: int) -> list[dict] | None:
    """Milestone 2 hybrid search: ChromaDB + BM25 joined by reciprocal rank fusion."""
    global _m2_index
    if os.getenv("EMBED_BACKEND", "m2") != "m2" or not query:
        return None
    try:
        from m2_rag_pipeline import Index
        texts = {Path(f).stem: fs_tools.read_file(f) for f in fs_tools.list_files(folder)}
        fingerprint = hashlib.sha256(json.dumps(texts).encode()).hexdigest()
        if _m2_index[0] != fingerprint:
            # Milestone 2 filters by role, so every resume is marked readable by "hr".
            chunks = [{"chunk_id": cid, "heading_path": cid, "text": text, "role_hr": True}
                      for cid, text in texts.items()]
            _m2_index = (fingerprint, Index(chunks, name="resumes"))
        hits = _m2_index[1].search(query, "hr", k=min(top_k, len(texts)))
        return [{"candidate_id": h["chunk_id"], "score": round(h["rrf_score"], 4)} for h in hits]
    except Exception as error:
        print(f"[Milestone 2 search unavailable, using fallback: {error}]", file=sys.stderr)
        return None

def rag_search(query: str, folder: str = "data/resumes", top_k: int = 100) -> list[dict]:
    hits = milestone2_search(query, folder, top_k)
    if hits is None:
        hits = semantic_search(query, folder, top_k)
    return hits if hits is not None else bm25_search(query, folder, top_k)
