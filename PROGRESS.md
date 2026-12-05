# NeuroRoute Progress

## Done
- **Phase 0**: Repo skeleton, Python 3.11 `.venv`, [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml), [app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py), model wrappers ([app/models/base.py](file:///Users/sathwik/Development/new-project/app/models/base.py), [app/models/ollama.py](file:///Users/sathwik/Development/new-project/app/models/ollama.py), [app/models/openai_compat.py](file:///Users/sathwik/Development/new-project/app/models/openai_compat.py), [app/models/registry.py](file:///Users/sathwik/Development/new-project/app/models/registry.py)), live smoke check passed across all 4 Ollama models (`qwen2.5:1.5b`, `qwen2.5-coder:7b`, `llama3.2:3b`, `nomic-embed-text`).
- **Phase 1**:
  - Core typed schemas ([app/core/models.py](file:///Users/sathwik/Development/new-project/app/core/models.py)) with leakage-blocking `Query`, `RiskLevel` (`low`/`high`), `node_id`-linked `Diagnosis`, `NodeResult` (`load_duration_ms` & `inference_latency_ms`), and `Trace`.
  - SQLite trace store ([app/core/traces.py](file:///Users/sathwik/Development/new-project/app/core/traces.py)).
  - 9 fictional company documents for VelaGrid Systems (`eval/docs/01_*.md`–`09_*.md`).
  - Evaluation schema ([eval/schemas.py](file:///Users/sathwik/Development/new-project/eval/schemas.py)), deterministic dataset builder ([eval/build_dataset.py](file:///Users/sathwik/Development/new-project/eval/build_dataset.py)), 100-query balanced dataset ([eval/queries.jsonl](file:///Users/sathwik/Development/new-project/eval/queries.jsonl): 40 tuning / 60 test, 25 per type), and human-reviewable [eval/REVIEW.md](file:///Users/sathwik/Development/new-project/eval/REVIEW.md).
  - Deterministic graders ([eval/graders.py](file:///Users/sathwik/Development/new-project/eval/graders.py)) and Phase 1 test suite ([tests/test_schemas_and_graders.py](file:///Users/sathwik/Development/new-project/tests/test_schemas_and_graders.py)): 11 passed in 0.60s.

## Broken / Blocked
- None.

## Next
- Wait for user review of [eval/REVIEW.md](file:///Users/sathwik/Development/new-project/eval/REVIEW.md), then start Phase 2: hybrid retrieval (BM25 + FAISS), restricted AST calculator, and isolated subprocess code runner.
