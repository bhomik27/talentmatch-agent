"""Scores one resume against the requirements. Shared by ranking and the candidate tools."""
import re

import fs_tools
from requirements_tools import find_skills, find_years

def evaluate(candidate_id: str, req: dict) -> dict:
    text = fs_tools.read_file(f"data/resumes/{candidate_id}.txt")
    name = re.search(r"Name: (.+)", text).group(1)
    years = find_years(text) or 0
    skills = set(find_skills(re.search(r"Skills: (.+)", text).group(1)))
    must, nice = req["must_have"], req["nice_to_have"]
    matched = [s for s in must + nice if s in skills]
    missing = [s for s in must if s not in skills]
    must_cov = sum(s in skills for s in must) / len(must) if must else 1.0
    nice_cov = sum(s in skills for s in nice) / len(nice) if nice else 0.0
    exp = min(years / req["min_years"], 1.0) if req["min_years"] else 1.0
    score = round(100 * (0.7 * must_cov + 0.2 * exp + 0.1 * nice_cov), 1)
    meets = not missing and years >= req["min_years"]
    reason = (f"matched {', '.join(matched) or 'nothing'}; missing must-haves: "
              f"{', '.join(missing) or 'none'}; {years} of {req['min_years']} required years")
    return {"candidate_id": candidate_id, "name": name, "score": score, "meets_all": meets,
            "years": years, "matched": matched, "missing": missing, "reason": reason}
