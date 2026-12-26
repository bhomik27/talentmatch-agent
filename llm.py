"""Tiny OpenRouter client (standard library only). Every call returns None on failure,
so the agent keeps working on rules when there is no key, network or quota."""
import json
import os
import sys
import urllib.request
from pathlib import Path

BASE = "https://openrouter.ai/api/v1"

def _load_env():
    env = Path(__file__).parent / ".env"
    if env.exists():
        for line in env.read_text(encoding="utf-8-sig").splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                key, value = line.split("=", 1)
                os.environ.setdefault(key.strip(), value.strip().strip("\"'"))

_load_env()

def enabled() -> bool:
    return bool(os.getenv("OPENROUTER_API_KEY")) and not os.getenv("LLM_OFF")

def _post(path: str, body: dict) -> dict | None:
    if not enabled():
        return None
    request = urllib.request.Request(
        BASE + path, data=json.dumps(body).encode(),
        headers={"Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
                 "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return json.load(response)
    except Exception as error:  # 429 = free quota or rate limit reached
        print(f"[LLM unavailable, using rules: {error}]", file=sys.stderr)
        return None

def chat(messages: list, tools: list) -> dict | None:
    """One turn with tool calling. Returns the assistant message."""
    data = _post("/chat/completions", {
        "model": os.getenv("LLM_MODEL", "openrouter/free"),
        "messages": messages, "tools": tools})
    try:
        return data["choices"][0]["message"]
    except (TypeError, KeyError, IndexError):
        return None

def ask(system: str, user: str) -> str | None:
    data = _post("/chat/completions", {
        "model": os.getenv("LLM_MODEL", "openrouter/free"),
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": user}]})
    try:
        return data["choices"][0]["message"]["content"].strip()
    except (TypeError, KeyError, IndexError, AttributeError):
        return None

def embed(texts: list[str]) -> list[list[float]] | None:
    data = _post("/embeddings", {
        "model": os.getenv("EMBED_MODEL", "nvidia/nemotron-3-embed-1b:free"),
        "input": texts})
    try:
        return [item["embedding"] for item in data["data"]]
    except (TypeError, KeyError):
        return None
