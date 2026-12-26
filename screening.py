"""Round 2 (deep analysis) and round 3 (hire / no-hire), with match reports."""
import fs_tools
from requirements_tools import find_skills

def deep_analysis(candidate: dict, req: dict) -> dict:
    text = fs_tools.read_file(f"data/resumes/{candidate['candidate_id']}.txt")
    used = find_skills(text.split("Summary:", 1)[-1])  # skills used in work, not only listed
    must = req["must_have"]
    proven = [s for s in must if s in used]
    evidence = len(proven) / len(must) if must else 1.0
    strengths = [f"Has {s}" + (" and describes using it" if s in used else "")
                 for s in candidate["matched"]]
    if candidate["years"] >= req["min_years"]:
        strengths.append(f"{candidate['years']} years of experience")
    gaps = [f"Missing must-have: {s}" for s in candidate["missing"]]
    short = req["min_years"] - candidate["years"]
    if short > 0:
        gaps.append(f"{short} year(s) short of the experience requirement")
    gaps += [f"Lists {s} but shows no work using it"
             for s in must if s in candidate["matched"] and s not in used]
    return {**candidate, "strengths": strengths, "gaps": gaps, "evidence": evidence,
            "deep_score": round(0.85 * candidate["score"] + 15 * evidence, 1)}

def recommend(person: dict, req: dict) -> dict:
    hire = person["meets_all"] and person["evidence"] > 0
    borderline = (not hire and len(person["missing"]) <= 1
                  and person["years"] >= req["min_years"] - 1)
    suggestions = []
    if borderline:
        suggestions = [f"Gain and show project work with {s}" for s in person["missing"]]
        if person["years"] < req["min_years"]:
            suggestions.append("Build more experience, or show work of comparable depth")
        if person["evidence"] < 1:
            suggestions.append("Describe projects that use the required skills")
    return {**person, "decision": "HIRE" if hire else "NO-HIRE",
            "borderline": borderline, "suggestions": suggestions}

def match_report(p: dict) -> str:
    def block(title, items):
        return [f"**{title}**"] + [f"- {i}" for i in items or ["None"]] + [""]
    label = p["decision"] + (" (borderline)" if p["borderline"] else "")
    lines = [f"## {p['name']} ({p['candidate_id']}): {label}",
             f"Score {p['score']}, after deep analysis {p['deep_score']}", ""]
    lines += block("Strengths", p["strengths"]) + block("Gaps", p["gaps"])
    if p["borderline"]:
        lines += block("Improvement suggestions", p["suggestions"])
    return "\n".join(lines)
