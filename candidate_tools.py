"""compare_candidates and generate_interview_questions."""
import fs_tools
import llm
from requirements_tools import find_skills
from scoring import evaluate

NO_REQ = {"must_have": [], "nice_to_have": [], "min_years": 0}

def compare_candidates(candidate_ids: list, requirements: dict | None = None) -> str:
    req = requirements or NO_REQ
    people = [evaluate(cid, req) for cid in candidate_ids]
    if len(people) < 2:
        return "I need at least two candidates to compare."
    rows = [("Candidate", [p["name"] for p in people]),
            ("Score", [str(p["score"]) for p in people]),
            ("Years", [str(p["years"]) for p in people])]
    for skill in req["must_have"] + req["nice_to_have"]:
        kind = "must" if skill in req["must_have"] else "nice"
        rows.append((f"{skill} ({kind})",
                     ["yes" if skill in p["matched"] else "no" for p in people]))
    return "\n".join(f"{label:22}" + "".join(f"{v:18}" for v in values)
                     for label, values in rows)

def generate_interview_questions(candidate_id: str, requirements: dict | None = None) -> str:
    req = requirements or NO_REQ
    person = evaluate(candidate_id, req)
    resume = fs_tools.read_file(f"data/resumes/{candidate_id}.txt")
    answer = llm.ask(
        "Write 5 short screening questions for this candidate. Probe their strongest skills "
        "and their gaps. Use only facts in the resume. Never ask about age, family, religion, "
        "health or other personal traits.",
        f"Requirements: {req}\nGaps: {person['missing']}\nResume:\n{resume}")
    if answer:
        return f"Questions for {person['name']}:\n{answer}"
    skills = person["matched"] or find_skills(resume)
    questions = [f"Describe a project where you used {s}. What did you build yourself?"
                 for s in skills[:3]]
    questions += [f"You do not list {s}. What is your experience with it?"
                  for s in person["missing"][:2]]
    questions.append("What was the hardest technical problem you solved recently?")
    return f"Questions for {person['name']}:\n" + "\n".join(
        f"{i}. {q}" for i, q in enumerate(questions, 1))
