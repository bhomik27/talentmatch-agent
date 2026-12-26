"""Agent-side wrapper around the Milestone 1 tools (m1_fs_tools.py, copied unchanged).
Adds one rule: every path must stay inside the project folder."""
from pathlib import Path

import m1_fs_tools as m1

ROOT = Path(__file__).parent.resolve()
M1_TYPES = {".txt", ".pdf", ".docx"}

def _safe(path: str) -> Path:
    full = (ROOT / path).resolve()
    if not full.is_relative_to(ROOT):
        raise ValueError(f"{path} is outside the project folder")
    return full

def list_files(folder: str, pattern: str = "*.txt") -> list[str]:
    directory = _safe(folder)
    return sorted(str((directory / f["name"]).relative_to(ROOT))
                  for f in m1.list_files(str(directory))
                  if "name" in f and Path(f["name"]).match(pattern))

def read_file(path: str) -> str:
    full = _safe(path)
    if full.suffix.lower() not in M1_TYPES:  # reports and caches
        return full.read_text(encoding="utf-8")
    result = m1.read_file(str(full))
    if not result["success"]:
        raise FileNotFoundError(result["error"])
    return result["content"]

def write_file(path: str, content: str) -> str:
    result = m1.write_file(str(_safe(path)), content)
    if not result["success"]:
        raise OSError(result["error"])
    return path

def search_in_files(folder: str, keyword: str) -> list[str]:
    return [f for f in list_files(folder)
            if m1.search_in_file(str(_safe(f)), keyword).get("match_count")]
