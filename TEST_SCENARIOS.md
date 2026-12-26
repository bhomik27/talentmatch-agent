# Test scenarios

Automated in tests/ (run `python -m pytest -q tests`, LLM off). Start each flow with:
`Find me candidates with React and 3+ years experience`

| # | Flow | You type | Expected | Test |
|---|---|---|---|---|
| 1 | Search | (the opening request) | Requirements React and 3 years; top 10 | test_natural_language_search |
| 2 | Compare | Compare the top 3 matches side by side | Table of 3 candidates | test_compare_top_three |
| 3 | Explain | why is #1 above #10? | Both reasons and the deciding factor | test_why_one_ranks_higher |
| 4 | Refine | drop React and add Python | New ranking and "What changed" | test_refine_explains_changes |
| 5 | Interview | interview questions for #2, then done | Questions, then exit | test_interview_questions_then_done |
| 6 | Screening | screen and recommend | 100 to 10, then hire / no-hire | test_screening_rounds |
| 7 | Report | report for #1 | Strengths and gaps | test_report_for_one_candidate |
