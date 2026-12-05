# NeuroRoute Progress

## Done
- **Phase 0**: Repo skeleton, Python 3.11 `.venv`, [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml), [app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py), model wrappers, live Ollama smoke checks passed across all 4 models.
- **Phase 1**: Core schemas ([app/core/models.py](file:///Users/sathwik/Development/new-project/app/core/models.py)), SQLite trace store ([app/core/traces.py](file:///Users/sathwik/Development/new-project/app/core/traces.py)), 9 VelaGrid docs, 100-query [eval/queries.jsonl](file:///Users/sathwik/Development/new-project/eval/queries.jsonl) + [eval/REVIEW.md](file:///Users/sathwik/Development/new-project/eval/REVIEW.md), graders ([eval/graders.py](file:///Users/sathwik/Development/new-project/eval/graders.py)), tuning baseline & failure audit ([eval/tuning_failures.md](file:///Users/sathwik/Development/new-project/eval/tuning_failures.md)).
- **Phase 2**: Restricted AST calculator, subprocess code runner, hybrid BM25 + FAISS retriever; 17 unit tests passed + tuning docs hit@3 = 10/10.
- **Phase 3**: Rule-based estimator with corpus probe, initial graph builder, resilient executor; 40/40 tuning estimator accuracy.
- **Phase 4**: Confidence checks, diagnosis dispatcher, diagnose-then-escalate controller; 23 unit tests passed.
- **Phase 5**: Baselines, 9-path static Oracle, frozen 60-query `test` benchmark run once (`e523be2` tagged `phase5-frozen-pre-test`, results saved in `eval/results/`): `neuroroute` 50/60 (83.3%) vs `always-small` 56.7%, `always-medium` 61.7%, `fixed` 88.3%, `oracle` 96.7%, at 3.4x lower cost and 2.9x faster p50 latency than `fixed`.
- **Phase 6**:
  - FastAPI backend ([app/api/main.py](file:///Users/sathwik/Development/new-project/app/api/main.py)) with `/health`, `/query`, `/traces`, `/traces/{trace_id}`, `/benchmark` (reads saved test results without rerunning), SQLite persistence, and readable Ollama-down/timeout error handling.
  - Streamlit dashboard ([ui/dashboard.py](file:///Users/sathwik/Development/new-project/ui/dashboard.py)) with Live Query tab (query box, budget mode, step-by-step execution path, escalation diagnosis & reason, confidence/latency/estimated-cost metrics, low-confidence warning, recent traces) and Benchmark Comparison tab (tables, charts, honest losses, confident wrong answers).
  - Verified zero frozen router/confidence/config/eval files modified since `phase5-frozen-pre-test`.
  - Verified all tests (`pytest -v`: 29 passed in 12.56s) and ran 3 non-eval demo queries twice each via FastAPI ([eval/run_demo_queries.py](file:///Users/sathwik/Development/new-project/eval/run_demo_queries.py)).

## Broken / Blocked
- None.

## Next
- Phase 7: Tesseract OCR image input (`app/tools/ocr.py`) and optional strong API model check (or Phase 8 if OCR/strong are cut).
