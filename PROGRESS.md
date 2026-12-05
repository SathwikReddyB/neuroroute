# NeuroRoute Progress

## Done
- Created repo skeleton (`app/`, `ui/`, `eval/`, `tests/`, `config.yaml`, `requirements.txt`, `.env.example`, `.gitignore`, `README.md`).
- Set up Python 3.11 `.venv` and installed all project dependencies.
- Implemented typed configuration loader ([app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py)) and model wrappers ([app/models/base.py](file:///Users/sathwik/Development/new-project/app/models/base.py), [app/models/ollama.py](file:///Users/sathwik/Development/new-project/app/models/ollama.py), [app/models/openai_compat.py](file:///Users/sathwik/Development/new-project/app/models/openai_compat.py), [app/models/registry.py](file:///Users/sathwik/Development/new-project/app/models/registry.py), [app/models/smoke.py](file:///Users/sathwik/Development/new-project/app/models/smoke.py)).
- Verified unit tests (`tests/test_models_smoke.py`: 5 passed) and live Ollama warmup/latency logging for `qwen2.5:1.5b`, `qwen2.5-coder:7b`, and `llama3.2:3b`.

## Broken / Blocked
- `nomic-embed-text` is not pulled yet (`ResponseError: model 'nomic-embed-text' not found (status code: 404)`), skipped per user instruction to pull manually. Must be pulled (`ollama pull nomic-embed-text`) before running live Phase 2 FAISS embeddings.

## Next
- Phase 1: implement core data models (`Query`, `Estimate`, `Node`, `NodeResult`, `Diagnosis`, `Trace`, `EvalCase`), SQLite trace store, fictional company docs (8-10 docs), 100-query `eval/queries.jsonl` + `eval/REVIEW.md`, and deterministic graders + tests.
