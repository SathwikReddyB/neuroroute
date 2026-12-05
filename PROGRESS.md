# NeuroRoute Progress

## Done
- **Phase 0**: Repo skeleton, Python 3.11 `.venv`, [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml), [app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py), model wrappers, live Ollama smoke checks passed across all 4 models.
- **Phase 1**: Core schemas ([app/core/models.py](file:///Users/sathwik/Development/new-project/app/core/models.py)), SQLite trace store ([app/core/traces.py](file:///Users/sathwik/Development/new-project/app/core/traces.py)), 9 VelaGrid docs, 100-query [eval/queries.jsonl](file:///Users/sathwik/Development/new-project/eval/queries.jsonl) + [eval/REVIEW.md](file:///Users/sathwik/Development/new-project/eval/REVIEW.md), graders ([eval/graders.py](file:///Users/sathwik/Development/new-project/eval/graders.py)), tuning baseline & failure audit ([eval/tuning_failures.md](file:///Users/sathwik/Development/new-project/eval/tuning_failures.md)).
- **Phase 2**: Restricted AST calculator, subprocess code runner, hybrid BM25 + FAISS retriever; 17 unit tests passed + tuning docs hit@3 = 10/10.
- **Phase 3**: Rule-based estimator with corpus probe, initial graph builder, resilient executor; 40/40 tuning estimator accuracy.
- **Phase 4**: Confidence checks, diagnosis dispatcher, diagnose-then-escalate controller; 23 unit tests passed.
- **Phase 5**:
  - Implemented baselines (`always-small`, `always-medium`, `retrieval+small`, `retrieval+medium`, `fixed`), 9-path static Oracle, and benchmark/chart generator ([eval/baselines.py](file:///Users/sathwik/Development/new-project/eval/baselines.py), [eval/benchmark.py](file:///Users/sathwik/Development/new-project/eval/benchmark.py), [tests/test_benchmark.py](file:///Users/sathwik/Development/new-project/tests/test_benchmark.py)).
  - Verified 26 unit tests (`pytest -v`: 26 passed in 13.03s) and dry-ran full benchmark on `tuning` split (caught & fixed query-number grounding in `check_docs`, `regenerate_grounded` -> `escalate:medium`, and redundant `7b` calc calls).
  - Froze code, prompts, and config (`e523be2`, tagged `phase5-frozen-pre-test`), then ran the 60-query `test` benchmark **once** with zero post-test tuning:
    - `always-small`: **34/60 (56.7%)** [43.3%, 70.0%], p50/p95 total 891/3879 ms, mean est. cost 182.8
    - `always-medium`: **37/60 (61.7%)** [48.3%, 73.4%], p50/p95 total 7175/23190 ms, mean est. cost 831.8
    - `retrieval+small`: **43/60 (71.7%)** [60.0%, 83.3%], p50/p95 total 2528/8163 ms, mean est. cost 708.5
    - `retrieval+medium`: **53/60 (88.3%)** [80.0%, 95.0%], p50/p95 total 10686/34713 ms, mean est. cost 2836.3
    - `fixed`: **53/60 (88.3%)** [80.0%, 95.0%], p50/p95 total 12768/36443 ms, mean est. cost 4250.8
    - `neuroroute`: **50/60 (83.3%)** [73.3%, 91.7%], p50/p95 total 4478/34791 ms, mean est. cost 1249.7, esc. rate 46.7%
    - `oracle`: **58/60 (96.7%)** [91.7%, 100.0%], p50/p95 total 1439/11452 ms, mean est. cost 565.0 (`oracle_none_correct=2`)
  - Saved raw traces, summary JSON, markdown report, and charts in `eval/results/`.

## Broken / Blocked
- None.

## Next
- Phase 6: FastAPI server (`app/api/main.py`) and Streamlit dashboard (`ui/dashboard.py`).
