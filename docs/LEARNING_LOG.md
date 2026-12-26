# Learning log

## Phase 1

### Run it
    pip install -r requirements.txt
    python make_sample_data.py
    python -m pytest -q tests
    python matching_agent.py jds/frontend.txt

### Concepts
1. **State** (AgentState) is the agent's shared memory. Each node returns only the keys it changes.
2. **Reducer**: `Annotated[list, operator.add]` appends to history. Other keys are overwritten.
3. **Nodes and edges**: a node is a function; an edge says what runs next.
4. **Conditional edge**: after feedback the graph ends, re-ranks or asks again.
5. **interrupt and checkpointer**: the graph pauses, saves state under a thread_id, and resumes with Command(resume=...). The interrupted node restarts from its top.

### Workflow mapping
START, parse_jd, extract_requirements, search_resumes, rank_candidates, generate_report,
human_feedback, END. The brief's "Parse JD" only cleans and records the input here.

### Design decisions
- Rules before LLM: runs offline, gives repeatable results and is easy to test.
- Retrieval finds candidates; a separate scorer ranks them, so each rank can be explained.
- Score = 70% must-have coverage + 20% experience + 10% nice-to-have.
  Candidates meeting every must-have and the years sort first. These weights are a choice; change and observe.

### What went wrong
- A test expected nice-to-haves in the wrong order. The code keeps JD order, so the test was fixed.

### Known limits
- Only skills in the SKILLS list are recognised.
- "drop React, add AWS" in one reply treats both as removals.
- "3 years" is read as a minimum, and the first number of years in the text wins.
- Retrieval is BM25 keyword search, not embedding-based RAG.
- State is held in memory and is lost when the program exits.

### Try it yourself
1. Change the weights in evaluate() and see who moves.
2. Add a skill to SKILLS and ROLES, then write a test for it.
3. Fix the "drop React, add AWS" limit.

### Questions to check yourself
- Why does history need a reducer but shortlist does not?
- Why must nothing with side effects come before interrupt()?

## Phase 2

### Concepts
1. **Intent routing**: `understand` labels each message; a conditional edge picks the node.
2. **Cycles**: answer nodes return to human_feedback, so the conversation can go on.
3. **LLM as translator**: rules run first; the LLM only rewrites unclear messages into a command.
4. **Tools**: compare_candidates and generate_interview_questions are plain functions the nodes call.
5. **RAG retrieval**: resumes become vectors once (cached); the query is matched by cosine similarity.
6. **Graceful fallback**: no key or no quota means BM25 and template questions.

### Honest limits
- Ranking is rule-based over all 100 resumes, so retrieval barely changes the final order.
- With the LLM on, resume text is sent to OpenRouter. Use only synthetic or permitted resumes.
- "find ..." starts a fresh search; other messages edit the current requirements.

### Question to check yourself
- Why is the LLM not allowed to change the ranking directly?

## Phase 3

### Concepts
1. **Multi-round screening**: round 1 is cheap and covers all 100; rounds 2 and 3 look only at 10.
2. **State between nodes**: deep_analysis writes `analysis`; recommend reads it and writes `decisions`.
3. **Explainable decisions**: HIRE = every requirement met AND at least one must-have shown in work.
   Borderline = at most one must-have missing and at most one year short.
4. **LLM narrates, rules decide**: the summary cannot change a decision.

### Honest limits
- "Shown in work" only checks the resume's Summary text, which is very short in the sample data.
- The thresholds are my choice, not from the brief. These are suggestions for a human to review.

### Question to check yourself
- Why analyse only 10 candidates in round 2 instead of all 100?

## Phase 4: interface and submission
- Streamlit reruns the script on every interaction, so the graph is kept in `st.session_state`.
- Naming that alias `state` and then using `state.values` clashed with a built-in method. The browser test caught it.
- A free embedding model stopped being served (404, then 400). Lesson: always have a fallback.

## Phase 5: connecting Milestones 1 and 2
- Both were copied unchanged and wrapped, so their code and this project's rules stay separate.
- Tool calling: the model chooses a tool, Python runs it, and the result goes back to the model.
- An `EMBED_MODEL` setting meant for one search path was read by another. Lesson: name settings clearly.
- The Milestone 1 path check allowed `.env`. The agent limits the model to resume, job and report folders.
