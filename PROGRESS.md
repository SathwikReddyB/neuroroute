# NeuroRoute Progress

## Done
- **Phase 0**: Repo skeleton, Python 3.11 `.venv`, [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml), [app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py), model wrappers, and live Ollama smoke checks passed across all 4 models (`qwen2.5:1.5b`, `qwen2.5-coder:7b`, `llama3.2:3b`, `nomic-embed-text`).
- **Phase 1 (updated)**:
  - Core schemas ([app/core/models.py](file:///Users/sathwik/Development/new-project/app/core/models.py)) and SQLite trace store ([app/core/traces.py](file:///Users/sathwik/Development/new-project/app/core/traces.py)).
  - 9 fictional company documents (`eval/docs/01_*.md`–`09_*.md`).
  - Strengthened graders ([eval/graders.py](file:///Users/sathwik/Development/new-project/eval/graders.py)): requires ALL `required_terms` slots (with fair variants), enforces whole-token/whole-number boundary matching (`0` vs `100`/`0.5`/`5.5`, `ast` vs `last`), and rejects multi-candidate/hedging answers.
  - Upgraded 32 items (8 per type, including multi-doc/calculation `docs` queries, edge-case `code` tasks, multi-step `math`, and reasoning `chat` queries), removed `git checkout -b` alias from `chat_019`, clarified repeated-spaces behavior in `code_012`, kept fixed 40/60 split, and regenerated [eval/queries.jsonl](file:///Users/sathwik/Development/new-project/eval/queries.jsonl) and [eval/REVIEW.md](file:///Users/sathwik/Development/new-project/eval/REVIEW.md).
  - Unit & false-positive grader tests ([tests/test_schemas_and_graders.py](file:///Users/sathwik/Development/new-project/tests/test_schemas_and_graders.py)): 12 passed in 0.60s.
  - Tuning-split-only baseline ([eval/tuning_baseline.py](file:///Users/sathwik/Development/new-project/eval/tuning_baseline.py)): `small` 23/40 (57.5%), `medium` 26/40 (65.0%).

## Broken / Blocked
- None.

## Next
- Wait for user review of regenerated [eval/REVIEW.md](file:///Users/sathwik/Development/new-project/eval/REVIEW.md) and approval before starting Phase 2.
