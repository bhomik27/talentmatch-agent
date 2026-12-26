# TalentMatch: agentic resume matching

![tests](../../actions/workflows/tests.yml/badge.svg)

A LangGraph agent that ranks 100 resumes against a job description, explains every rank,
runs a three-round screening and recommends hire or no-hire for a person to review.

![Application screenshot](docs/app.png)

## Features
- Separates must-have from nice-to-have requirements
- Natural language chat: compare, "why does A rank above B?", change requirements
- Explains how rankings change after an edit
- Match reports with strengths, gaps and suggestions for borderline candidates
- Interview question generation
- LLM tool calling over file and search tools
- Works without an API key (rules and templates)

## Architecture
![State machine](docs/state_machine.png)

The graph parses the job description, extracts requirements, searches, ranks and reports.
It then pauses with `interrupt()`, classifies the next message and routes it to a node.

| Layer | Files |
|---|---|
| Interface | `app.py` (Streamlit), `matching_agent.py` (CLI) |
| Orchestration | `matching_agent.py`: state, nodes, edges |
| Decisions | `requirements_tools.py`, `scoring.py`, `screening.py`, `candidate_tools.py` |
| Tools | `agent_tools.py`, `fs_tools.py`, `rag_tool.py` |
| Reused projects | `m1_fs_tools.py`, `m2_rag_pipeline.py` |
| Model access | `llm.py` (OpenRouter) |

## Quick start
Requires Python 3.10 or newer.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -r requirements-rag.txt   # optional: Milestone 2 hybrid search
cp .env.example .env                  # optional: add your OpenRouter key
python -m streamlit run app.py
```

Command line: `python matching_agent.py jds/frontend.txt`

## Example requests
```text
Compare the top 3 matches side by side
Why did John rank higher than Jane?
add AWS
screen and recommend
interview questions for #1
which resumes mention Kubernetes?
```

## Design decisions
| Decision | Reason |
|---|---|
| Rules rank candidates, not the LLM | Repeatable and explainable |
| LLM rewrites unclear messages into commands | Flexibility without giving it control of results |
| Fallbacks for search and LLM | Free models can be unavailable |
| Model file access limited to data and report folders | Keeps secrets and code out of reach |

**Score:** 70% must-have skills, 20% experience, 10% nice-to-have.
**Hire:** every requirement met and at least one must-have shown in the resume summary.
**Borderline:** not hired, at most one must-have missing and at most one year short.

## Testing
```bash
python -m pytest -q tests
```
Tests run offline without a key. See [test scenarios](docs/TEST_SCENARIOS.md).

## Limitations
- Resumes are synthetic `.txt` files. Job descriptions can be TXT, PDF or DOCX.
- Only skills in a fixed list are recognised.
- Search results do not change the rule-based order.
- The deeper analysis reads only the short resume summary.
- Conversation state is kept in memory.
- With a key set, resume text may be sent to OpenRouter and the model provider.
- This is a learning project, not a system for real hiring decisions.

## Project history
- [Development plan](docs/DEVELOPMENT_PLAN.md) and [learning log](docs/LEARNING_LOG.md)
- Milestone 1: [llm-file-assistant](https://github.com/bhomik27/llm-file-assistant)
- Milestone 2: [Permission-aware-RAG](https://github.com/bhomik27/Permission-aware-RAG)
