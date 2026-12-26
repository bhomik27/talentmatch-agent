"""Streamlit interface for the matching agent. Run: python -m streamlit run app.py"""
import tempfile
import uuid
from pathlib import Path

import streamlit as st
from langgraph.types import Command

import fs_tools
import llm
import m1_fs_tools
from matching_agent import build_graph
from requirements_tools import extract_requirements
from screening import match_report

st.set_page_config(page_title="TalentMatch", page_icon="🎯", layout="wide")
st.markdown("""<style>
.block-container {padding-top: 1.5rem; max-width: 1200px;}
.hero {background: linear-gradient(120deg,#312E81,#4F46E5); color: white;
       padding: 1.1rem 1.5rem; border-radius: 14px; margin-bottom: 1rem;}
.hero h1 {color: white; font-size: 1.7rem; margin: 0; padding: 0;}
.hero p {margin: .25rem 0 0; opacity: .85;}
[data-testid="stMetric"] {background: white; border: 1px solid #E2E8F0;
       border-radius: 12px; padding: .7rem 1rem;}
</style>
<div class="hero"><h1>🎯 TalentMatch</h1>
<p>Agentic resume screening with explainable rankings, built on LangGraph</p></div>""",
            unsafe_allow_html=True)
state = st.session_state

def run(payload):
    """Run the graph until it pauses or ends, noting which nodes ran."""
    steps = []
    for chunk in state.graph.stream(payload, state.config, stream_mode="updates"):
        steps += [node for node in chunk if node != "__interrupt__"]
    state.trace.append(steps)
    snapshot = state.graph.get_state(state.config)
    state.agent, state.finished = snapshot.values, not snapshot.next

def start(jd: str):
    state.graph = build_graph()
    state.config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    state.trace = []
    run({"jd": jd})

def uploaded_text(upload) -> str:
    """Read an uploaded TXT, PDF or DOCX with the Milestone 1 read_file tool."""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / ("jd" + Path(upload.name).suffix.lower())
        path.write_bytes(upload.getvalue())
        result = m1_fs_tools.read_file(str(path))
    if not result["success"]:
        st.error(result["error"])
        return ""
    return result["content"]

def comparison_table(text: str):
    rows = [(line[:22].strip(), [line[i:i + 18].strip() for i in range(22, len(line), 18)])
            for line in text.splitlines()]
    names = rows[0][1]
    st.dataframe([{"": label, **{f"{i}. {n}": v for i, (n, v) in enumerate(zip(names, values), 1)}}
                  for label, values in rows[1:]], hide_index=True, width="stretch")

def show(message: dict):
    text = message["content"]
    if text.startswith(("Requirements:", "Round 2:")):
        return  # internal progress notes, visible under Agent trace
    user = message["role"] == "user"
    with st.chat_message("user" if user else "assistant"):
        if user:
            st.text(text)
        elif text.startswith("# Shortlist"):
            st.markdown("**Shortlist updated.** See the Shortlist tab for the top 10.")
            if "What changed:" in text:
                st.markdown("**What changed**")
                for line in text.split("What changed:\n", 1)[1].splitlines():
                    st.markdown(f"- {line.strip()}")
            elif "did not change" in text:
                st.markdown("The top 10 did not change.")
        elif text.startswith("Candidate  "):
            comparison_table(text)
        else:
            st.markdown(text.replace("\n", "  \n").replace("#", "\\#")
                        if not text.startswith("## ") else text)

with st.sidebar:
    st.header("📄 Job description")
    upload = st.file_uploader("Upload a TXT, PDF or Word file (optional)", type=["txt", "pdf", "docx"])
    default = uploaded_text(upload) if upload else fs_tools.read_file("jds/frontend.txt")
    jd = st.text_area("Edit or paste a request", default, height=220)
    if st.button("Start matching", type="primary", width="stretch"):
        if not extract_requirements(jd)["must_have"]:
            st.warning("I found no must-have skill that I recognise in this text.")
        else:
            with st.spinner("Searching and ranking resumes..."):
                start(jd)
    st.caption("🟢 LLM connected" if llm.enabled() else "⚪ LLM off, rules only")
    if "agent" in state:
        req = state.agent["requirements"]
        st.subheader("Current requirements")
        st.markdown("**Must have**  \n" + (" ".join(f":violet-badge[{s}]" for s in req["must_have"]) or "none"))
        st.markdown("**Nice to have**  \n" + (" ".join(f":gray-badge[{s}]" for s in req["nice_to_have"]) or "none"))
        st.markdown(f"**Experience**  \n{req['min_years']}+ years")

if "agent" not in state:
    for column, (title, body) in zip(st.columns(3), [
            ("1. Describe the role", "Paste a job description in the sidebar."),
            ("2. Explore matches", "Compare candidates and ask why they rank that way."),
            ("3. Screen", "Get match reports and hire / no-hire recommendations.")]):
        with column.container(border=True):
            st.subheader(title)
            st.write(body)
    st.stop()

agent = state.agent
decisions = agent.get("decisions")
metrics = st.columns(4)
metrics[0].metric("Resumes screened", len(agent["ranking"]))
metrics[1].metric("Meet all requirements", sum(c["meets_all"] for c in agent["ranking"]))
metrics[2].metric("Top score", agent["shortlist"][0]["score"])
metrics[3].metric("Recommended to hire",
                  sum(d["decision"] == "HIRE" for d in decisions) if decisions else "–")

chat_tab, list_tab, report_tab, trace_tab = st.tabs(
    ["💬 Assistant", "🏆 Shortlist", "📋 Screening reports", "🧭 Agent trace"])

with chat_tab:
    with st.container(height=430):  # scrolls to the newest message
        for item in agent["history"]:
            show(item)
    message = None
    if not state.finished:
        quick = {"Compare top 3": "Compare the top 3 matches side by side",
                 "Why #1 over #10?": "Why is #1 above #10?",
                 "Screen and recommend": "Screen and recommend",
                 "Interview questions": "Interview questions for #1"}
        for column, (label, command) in zip(st.columns(4), quick.items()):
            if column.button(label, width="stretch"):
                message = command
    else:
        st.success("Session finished. Press Start matching to begin again.")
    typed = st.chat_input("Ask a question or change requirements", disabled=state.finished)
    message = typed or message
    if message:
        with st.spinner("Thinking..."):
            run(Command(resume=message))
        st.rerun()

with list_tab:
    rows = [{"Rank": i, "Candidate": c["name"], "ID": c["candidate_id"], "Score": c["score"],
             "Years": c["years"], "Meets all": c["meets_all"],
             "Matched": ", ".join(c["matched"]), "Missing": ", ".join(c["missing"]) or "none"}
            for i, c in enumerate(agent["shortlist"], 1)]
    st.dataframe(rows, hide_index=True, width="stretch", column_config={
        "Score": st.column_config.ProgressColumn(min_value=0, max_value=100, format="%.1f")})
    st.download_button("Download shortlist report", agent["report"], "shortlist.md")

with report_tab:
    if decisions:
        st.caption("From the last screening run. Screen again after changing requirements.")
        for person in decisions:
            icon = "✅" if person["decision"] == "HIRE" else "🟡" if person["borderline"] else "❌"
            with st.expander(f"{icon} {person['name']} · {person['decision']} · {person['deep_score']}"):
                st.markdown(match_report(person))
        st.download_button("Download all reports",
                           "\n".join(map(match_report, decisions)), "screening.md")
    else:
        st.info("Run 'Screen and recommend' to see match reports.")

with trace_tab:
    left, right = st.columns([3, 2])
    with left:
        st.subheader("Nodes run in each turn")
        for turn, steps in enumerate(state.trace, 1):
            with st.container(border=True):
                st.markdown(f"**Turn {turn}**  \n" + " → ".join(f"`{s}`" for s in steps))
    right.image("docs/state_machine.png", caption="LangGraph state machine")