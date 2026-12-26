"""extract_requirements(jd): split a job description into must-have and nice-to-have.
Rule-based so it runs with no API key. Phase 2 can put an LLM behind the same signature."""
import re

SKILLS = ["React", "JavaScript", "TypeScript", "CSS", "HTML", "Redux", "Next.js", "GraphQL",
          "Python", "Django", "FastAPI", "PostgreSQL", "Docker", "AWS", "Java", "Redis",
          "Node.js", "MongoDB", "SQL", "Machine Learning", "PyTorch", "Pandas",
          "Kubernetes", "Terraform", "CI/CD"]
NICE_CUES = re.compile(r"nice[- ]to[- ]have|preferred|bonus|\bplus\b|good to have|desirable", re.I)
MUST_CUES = re.compile(r"must[- ]have|required|requirements|mandatory", re.I)

def find_skills(text: str) -> list[str]:
    # Look-arounds stop "Java" matching inside "JavaScript", and "SQL" inside "PostgreSQL".
    return [s for s in SKILLS
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(s)}(?![A-Za-z0-9])", text, re.I)]

def find_years(text: str) -> int | None:
    m = re.search(r"(\d+)\s*\+?\s*(?:years|yrs)", text, re.I)
    return int(m.group(1)) if m else None

def extract_requirements(jd: str) -> dict:
    must, nice, section = [], [], "must"
    for line in jd.splitlines():
        is_header = line.strip().endswith(":")
        if is_header:
            if NICE_CUES.search(line):
                section = "nice"
            elif MUST_CUES.search(line):
                section = "must"
            continue
        for sentence in re.split(r"(?<=[.;!?])\s+", line):
            bucket = nice if section == "nice" or NICE_CUES.search(sentence) else must
            bucket.extend(find_skills(sentence))
    must = list(dict.fromkeys(must))
    nice = [s for s in dict.fromkeys(nice) if s not in must]
    return {"must_have": must, "nice_to_have": nice, "min_years": find_years(jd) or 0}
