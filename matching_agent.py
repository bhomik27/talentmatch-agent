"""Resume matching agent (LangGraph). Phase 3: conversation, multi-round screening, match reports."""
import operator
import re
import sys
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

import fs_tools
import llm
from agent_tools import run_tools
from candidate_tools import compare_candidates, generate_interview_questions
from rag_tool import rag_search
from requirements_tools import NICE_CUES, extract_requirements, find_skills, find_years
from scoring import evaluate
from screening import deep_analysis, match_report, recommend

class AgentState(TypedDict, total=False):
    history: Annotated[list[dict], operator.add]  # reducer: new messages are appended
    jd: str
    requirements: dict                            # must_have, nice_to_have, min_years
    retrieved: list[dict]
    ranking: list[dict]                           # every candidate, ranked, with reasoning
    shortlist: list[dict]                         # top 10 of the ranking
    previous_shortlist: list[dict]
    analysis: list[dict]                          # round 2 results
    decisions: list[dict]                         # round 3 results
    report: str
    message: str                                  # what the user just typed
    intent: str
    reply: str                                    # what the agent answers

def say(text: str) -> list[dict]:
    return [{"role": "agent", "content": text}]

def answer(text: str) -> dict:
    return {"reply": text, "history": say(text)}

# ---------- search pipeline ----------
def parse_jd(state: AgentState):
    jd = state["jd"].strip()
    if not jd:
        raise ValueError("The job description is empty")
    return {"jd": jd, "history": [{"role": "user", "content": jd}]}

def extract_node(state: AgentState):
    req = extract_requirements(state["jd"])
    return {"requirements": req, "history": say(f"Requirements: {req}")}

def search_resumes(state: AgentState):
    req = state["requirements"]
    hits = rag_search(" ".join(req["must_have"] + req["nice_to_have"]))
    # Round 1 must screen every resume, including those the search did not match.
    seen = {h["candidate_id"] for h in hits}
    hits += [{"candidate_id": cid, "score": 0.0}
             for cid in (f.replace("\\", "/").split("/")[-1][:-4]
                         for f in fs_tools.list_files("data/resumes")) if cid not in seen]
    return {"retrieved": hits}

def rank_candidates(state: AgentState):
    scored = [evaluate(h["candidate_id"], state["requirements"]) for h in state["retrieved"]]
    scored.sort(key=lambda c: (not c["meets_all"], -c["score"], -c["years"], c["candidate_id"]))
    return {"previous_shortlist": state.get("shortlist", []),
            "ranking": scored, "shortlist": scored[:10]}

def explain_changes(old: list[dict], ranking: list[dict]) -> str:
    before = {c["candidate_id"]: i for i, c in enumerate(old, 1)}
    after = {c["candidate_id"]: i for i, c in enumerate(ranking, 1)}
    lines = []
    for i, c in enumerate(ranking[:10], 1):
        was = before.get(c["candidate_id"])
        if was != i:
            moved = "new in top 10" if was is None else f"was #{was}"
            lines.append(f"  {c['name']}: now #{i}, {moved} ({c['reason']})")
    for c in old:
        now = after.get(c["candidate_id"])
        if now is None or now > 10:
            lines.append(f"  {c['name']}: left the top 10")
    return "What changed:\n" + "\n".join(lines) if lines else "The top 10 did not change."

def generate_report(state: AgentState):
    lines = ["# Shortlist", "", f"Requirements: {state['requirements']}", ""]
    for i, c in enumerate(state["shortlist"], 1):
        flag = "meets all" if c["meets_all"] else "has gaps"
        lines.append(f"{i}. {c['name']} ({c['candidate_id']}), {c['score']}, {flag}: {c['reason']}")
    if not state["shortlist"]:
        lines.append("No candidates matched any requirement.")
    report = "\n".join(lines) + "\n"
    fs_tools.write_file("reports/shortlist.md", report)
    reply = report
    if state.get("previous_shortlist"):
        reply += "\n" + explain_changes(state["previous_shortlist"], state["ranking"])
    return {"report": report, **answer(reply)}

# ---------- conversation ----------
def classify(message: str) -> str:
    text = message.lower().strip()
    if text in {"done", "approve", "exit", "quit", "bye"}:
        return "done"
    if (not re.match(r"(add|drop|remove|without)\b", text)
            and re.search(r"\b(list|read|open|summari[sz]e|save|write)\b|\bmention|\bfiles?\b", text)):
        return "files"
    if re.search(r"\bcompare\b|side by side", text):
        return "compare"
    if re.search(r"\bwhy\b", text):
        return "why"
    if re.search(r"\bquestions?\b|\binterview\b", text):
        return "questions"
    if re.search(r"\breport\b", text):
        return "report"
    if re.search(r"\bscreen|\bhire\b|\brecommend", text):
        return "screen"
    if find_skills(message) or find_years(message) is not None:
        return "refine"
    return "unknown"

def understand(state: AgentState):
    message = state["message"]
    intent = classify(message)
    if intent == "unknown":
        # The LLM only rewrites the request into a command. The code still does the work.
        command = llm.ask(
            "Rewrite the recruiter's message as exactly one command and nothing else: "
            "'add <skill>', 'drop <skill>', '<N> years', 'compare top <N>', "
            "'why <name> <name>', 'interview questions <name>', 'screen', 'report <name>', "
            "'done' or 'unknown'.",
            message)
        if command and classify(command) != "unknown":
            message, intent = command, classify(command)
    return {"message": message, "intent": intent}

def mentioned(message: str, ranking: list[dict]) -> list[dict]:
    """Candidates named by ID, #rank, full name or first name, in the order typed."""
    found = []
    for i, c in enumerate(ranking, 1):
        first = c["name"].split()[0]
        for pattern in (c["candidate_id"], rf"#{i}(?!\d)", c["name"], first):
            prefix = "" if pattern.startswith("#") else r"\b"
            m = re.search(prefix + pattern + ("" if pattern.startswith("#") else r"\b"),
                          message, re.I)
            # one candidate per mention: the highest ranked wins a shared first name
            if m and all(abs(m.start() - pos) > 0 for pos, _ in found):
                found.append((m.start(), c))
                break
    return [c for _, c in sorted(found, key=lambda x: x[0])]

def compare_node(state: AgentState):
    people = mentioned(state["message"], state["ranking"])
    if len(people) < 2:
        n = re.search(r"top\s*(\d+)", state["message"], re.I)
        people = state["shortlist"][:int(n.group(1)) if n else 3]
    ids = [c["candidate_id"] for c in people]
    return answer(compare_candidates(ids, state["requirements"]))

def why_node(state: AgentState):
    people = mentioned(state["message"], state["ranking"])[:2]
    if len(people) < 2:
        return answer("Name two candidates, for example: why is #1 above #2?")
    order = [c["candidate_id"] for c in state["ranking"]]
    a, b = sorted(people, key=lambda c: order.index(c["candidate_id"]))
    ra, rb = order.index(a["candidate_id"]) + 1, order.index(b["candidate_id"]) + 1
    if a["meets_all"] != b["meets_all"]:
        decider = f"{a['name']} meets every requirement and {b['name']} does not."
    elif a["score"] != b["score"]:
        decider = f"{a['name']} has the higher score ({a['score']} against {b['score']})."
    elif a["years"] != b["years"]:
        decider = f"Scores are tied, so more experience decides ({a['years']} against {b['years']})."
    else:
        decider = "They are tied on score and years, so the order is by candidate ID only."
    return answer(f"#{ra} {a['name']}: {a['reason']}\n#{rb} {b['name']}: {b['reason']}\n{decider}")

def questions_node(state: AgentState):
    people = mentioned(state["message"], state["ranking"]) or state["shortlist"][:1]
    if not people:
        return answer("There is no candidate to ask about yet.")
    return answer(generate_interview_questions(people[0]["candidate_id"], state["requirements"]))

def deep_analysis_node(state: AgentState):
    # Round 1 is the top 10 out of every resume (the shortlist).
    req = state["requirements"]
    analysis = [deep_analysis(c, req) for c in state["shortlist"]]
    analysis.sort(key=lambda c: (not c["meets_all"], -c["deep_score"], c["candidate_id"]))
    return {"analysis": analysis,
            "history": say(f"Round 2: analysed {len(analysis)} candidates in depth.")}

def recommend_node(state: AgentState):
    req = state["requirements"]
    decisions = [recommend(p, req) for p in state["analysis"]]
    table = "\n".join(
        f"{p['decision']:8} {p['name']} ({p['deep_score']})" + (" borderline" if p["borderline"] else "")
        for p in decisions)
    text = (f"Round 1: {len(state['ranking'])} resumes ranked, top {len(decisions)} kept.\n"
            f"Round 2: deep analysis done.\nRound 3:\n{table}\n"
            "Full reports: reports/screening.md")
    summary = llm.ask(
        "Summarise this screening for a recruiter in under 100 words. Do not change or "
        "question any decision, and add no facts.", f"Requirements: {req}\n{table}")
    if summary:
        text += f"\n\nSummary: {summary}"
    fs_tools.write_file("reports/screening.md", "# Screening report\n\n"
                        + f"Requirements: {req}\n\n" + "\n".join(map(match_report, decisions)))
    return {"decisions": decisions, **answer(text)}

def report_node(state: AgentState):
    req = state["requirements"]
    people = mentioned(state["message"], state["ranking"]) or state["shortlist"][:1]
    if not people:
        return answer("There is no candidate to report on yet.")
    return answer(match_report(recommend(deep_analysis(people[0], req), req)))

def files_node(state: AgentState):
    text = run_tools(state["message"])
    return answer(text or "File questions need the LLM, which is not available right now.")

def refine_node(state: AgentState):
    message = state["message"]
    if re.match(r"\s*(find|search|show|get)\b", message, re.I):  # a fresh search
        req = extract_requirements(message)
        return {"requirements": req} if req != state["requirements"] else {"intent": "unchanged"}
    req = {k: (list(v) if isinstance(v, list) else v) for k, v in state["requirements"].items()}
    # Split before each verb so "drop React and add AWS" is two separate changes.
    for part in re.split(r"(?=\b(?:add|drop|remove|without)\b)", message, flags=re.I):
        removing = re.match(r"(drop|remove|without)\b", part, re.I)
        for s in find_skills(part):
            for bucket in ("must_have", "nice_to_have"):
                if s in req[bucket]:
                    req[bucket].remove(s)
            if not removing:
                req["nice_to_have" if NICE_CUES.search(part) else "must_have"].append(s)
    years = find_years(message)
    if years is not None:
        req["min_years"] = years
    if req == state["requirements"]:
        return {"intent": "unchanged"}
    return {"requirements": req}

def unknown_node(state: AgentState):
    return answer("I did not find a change or a question in that. Try: add AWS, "
                  "compare top 3, why is #1 above #2, interview questions for #1, "
                  "screen, report for #1, done.")

def human_feedback(state: AgentState):
    # interrupt() pauses the graph. On resume this node runs again from the top,
    # so nothing with side effects may come before this line.
    message = interrupt("Ask a question, change requirements, or type 'done'.").strip()
    return {"message": message, "history": [{"role": "user", "content": message}]}

def build_graph(checkpointer=None):
    g = StateGraph(AgentState)
    for name, fn in [("parse_jd", parse_jd), ("extract_requirements", extract_node),
                     ("search_resumes", search_resumes), ("rank_candidates", rank_candidates),
                     ("generate_report", generate_report), ("human_feedback", human_feedback),
                     ("understand", understand), ("refine", refine_node),
                     ("compare", compare_node), ("explain", why_node),
                     ("interview_questions", questions_node), ("clarify", unknown_node),
                     ("deep_analysis", deep_analysis_node), ("recommend", recommend_node),
                     ("match_report", report_node), ("file_assistant", files_node)]:
        g.add_node(name, fn)
    order = [START, "parse_jd", "extract_requirements", "search_resumes",
             "rank_candidates", "generate_report", "human_feedback", "understand"]
    for a, b in zip(order, order[1:]):
        g.add_edge(a, b)
    g.add_conditional_edges("understand", lambda s: s["intent"], {
        "done": END, "refine": "refine", "compare": "compare", "why": "explain",

        "questions": "interview_questions", "unknown": "clarify",
        "screen": "deep_analysis", "report": "match_report", "files": "file_assistant"})
    g.add_edge("deep_analysis", "recommend")
    g.add_conditional_edges(
        "refine", lambda s: "clarify" if s["intent"] == "unchanged" else "search_resumes",
        ["clarify", "search_resumes"])
    for name in ("compare", "explain", "interview_questions", "clarify",
                 "recommend", "match_report", "file_assistant"):
        g.add_edge(name, "human_feedback")
    return g.compile(checkpointer=checkpointer or InMemorySaver())

def main():
    if len(sys.argv) > 1:
        jd = fs_tools.read_file(sys.argv[1])
    else:
        jd = input("Paste a one-line request (e.g. Find me candidates with React and "
                   "3+ years experience)\n> ")
    print(f"[LLM: {'on' if llm.enabled() else 'off, rules only'}]")
    graph = build_graph()
    config = {"configurable": {"thread_id": "cli"}}
    result = graph.invoke({"jd": jd}, config)
    while "__interrupt__" in result:
        print("\n" + result["reply"])
        try:
            message = input(f"\n{result['__interrupt__'][0].value}\n> ")
        except EOFError:
            message = "done"
        result = graph.invoke(Command(resume=message), config)

if __name__ == "__main__":
    main()
