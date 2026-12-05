# NeuroRoute Progress

## Done
- **Phase 0**: Repo skeleton, Python 3.11 `.venv`, [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml), [app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py), model wrappers, live Ollama smoke checks passed across all 4 models.
- **Phase 1**: Core schemas ([app/core/models.py](file:///Users/sathwik/Development/new-project/app/core/models.py)), SQLite trace store ([app/core/traces.py](file:///Users/sathwik/Development/new-project/app/core/traces.py)), 9 VelaGrid docs, 100-query [eval/queries.jsonl](file:///Users/sathwik/Development/new-project/eval/queries.jsonl) + [eval/REVIEW.md](file:///Users/sathwik/Development/new-project/eval/REVIEW.md), graders ([eval/graders.py](file:///Users/sathwik/Development/new-project/eval/graders.py)), tuning baseline & failure audit ([eval/tuning_failures.md](file:///Users/sathwik/Development/new-project/eval/tuning_failures.md)).
- **Pre-Phase 2 & Phase 2**:
  - Set `temperature: 0.0` and `seed: 42` in [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml) and model wrappers ([app/models/ollama.py](file:///Users/sathwik/Development/new-project/app/models/ollama.py), [app/models/openai_compat.py](file:///Users/sathwik/Development/new-project/app/models/openai_compat.py)); added configurable per-task `escalation_orders` in [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml) and [app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py).
  - Removed the `math_009`-specific problem-clause stripping fallback from [eval/graders.py](file:///Users/sathwik/Development/new-project/eval/graders.py) in favor of one general fallback rule.
  - Implemented restricted AST calculator ([app/tools/calculator.py](file:///Users/sathwik/Development/new-project/app/tools/calculator.py)) rejecting imports, attribute access, and huge exponents.
  - Implemented subprocess temp-dir Python code runner ([app/tools/code_runner.py](file:///Users/sathwik/Development/new-project/app/tools/code_runner.py)) with syntax pre-check and timeout handling.
  - Implemented hybrid `rank-bm25` + `FAISS` (`nomic-embed-text`) retriever ([app/tools/retrieval.py](file:///Users/sathwik/Development/new-project/app/tools/retrieval.py)).
  - Verified all unit tests (`pytest -v`: 17 passed in 1.43s) and live tuning docs retrieval (`eval/check_retrieval_tuning.py`: hit@3 = 10/10, multi_doc_hit@3 = 2/2).

## Broken / Blocked
- None.

## Next
- Phase 3: rule-based complexity estimator (`app/router/estimator.py`), computation graph builder (`app/router/graph.py`), and graph executor (`app/router/executor.py`).
