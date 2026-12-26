# Development plan: resume matching agent (about 5 hours)

| Phase | Time | Builds | Brief coverage | Done when |
|---|---|---|---|---|
| 1. Foundation (built) | 0:00-1:15 | Sample data, AgentState, graph, file tools, retrieval, extract_requirements, basic feedback loop | Part A | Tests pass and a JD produces a ranked shortlist |
| 2. Conversation | 1:15-2:30 | Swap in Milestone 1 and 2 tools; LLM for understanding queries; compare_candidates; generate_interview_questions; CLI chat; explain "why did John rank higher than Jane" and ranking changes | Part A tools, Part B | The three example queries in the brief work |
| 3. Screening and explainability | 2:30-3:45 | 100 to top 10, deep analysis, hire/no-hire; match reports with strengths, gaps, suggestions for borderline candidates | Part C | One report per finalist with a reasoned recommendation |
| 4. Submission | 3:45-5:00 | 5+ conversation test flows, final state diagram, optional Streamlit UI, README, demo video | Submission guidelines | Checklist below is complete and the video is 5-6 minutes |

## Submission checklist
- [x] LangGraph implementation (matching_agent.py), Phase 1 scope
- [x] State diagram, first version (docs/state_machine.mmd)
- [ ] Chat interface (a minimal CLI exists; natural language comes in Phase 2)
- [ ] 5+ conversation test flows
- [ ] Demo video showing agent reasoning (recorded by you)

## Open items
- Milestone 1 file tools and Milestone 2 RAG tool: fs_tools.py and rag_tool.py are stand-ins.
- LLM provider and API key for Phase 2.
- Real resumes, if the assignment supplies them. The current 100 are synthetic.
- If time runs short, skip Streamlit: the brief accepts a CLI.

## Demo video outline
1. Problem and graph diagram (1 min)
2. JD to shortlist, showing state at each step (1.5 min)
3. Refine a requirement and explain the rank changes (1.5 min)
4. Compare, interview questions, hire/no-hire report (1.5 min)
