# NeuroRoute Progress

## Done
- **Phase 0**: Repo skeleton, Python 3.11 `.venv`, [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml), [app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py), model wrappers, live Ollama smoke checks passed across all 4 models.
- **Phase 1 (verified & calibrated on tuning split)**:
  - Core schemas ([app/core/models.py](file:///Users/sathwik/Development/new-project/app/core/models.py)), SQLite trace store ([app/core/traces.py](file:///Users/sathwik/Development/new-project/app/core/traces.py)), 9 VelaGrid docs (`eval/docs/`).
  - Hardened graders ([eval/graders.py](file:///Users/sathwik/Development/new-project/eval/graders.py)): `FINAL: <answer>` extraction, LaTeX fraction unwrapping (`\frac{1}{6}` -> `1/6`), strict `required_terms` conjunction, whole-token/whole-number boundaries, multi-candidate rejection.
  - Updated dataset ([eval/build_dataset.py](file:///Users/sathwik/Development/new-project/eval/build_dataset.py), [eval/queries.jsonl](file:///Users/sathwik/Development/new-project/eval/queries.jsonl), [eval/REVIEW.md](file:///Users/sathwik/Development/new-project/eval/REVIEW.md)): reworded `docs_012` (`"total dollar value of these benefits"`), added `O(logn)`/`O(log2 n)` aliases, confirmed `chat_022` requires all 4 ACID terms.
  - Unit tests ([tests/test_schemas_and_graders.py](file:///Users/sathwik/Development/new-project/tests/test_schemas_and_graders.py)): 12 passed in 0.63s.
  - Tuning split rerun ([eval/tuning_baseline.py](file:///Users/sathwik/Development/new-project/eval/tuning_baseline.py)) and failure audit ([eval/tuning_failures.md](file:///Users/sathwik/Development/new-project/eval/tuning_failures.md)): `small` 28/40 (70.0%), `medium` 28/40 (70.0%); 0 grader errors across all 24 failures. Test split untouched.

## Broken / Blocked
- None.

## Next
- Wait for approval to start Phase 2: hybrid retrieval (BM25 + FAISS), restricted AST calculator, and isolated subprocess code runner.
