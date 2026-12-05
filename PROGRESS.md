# NeuroRoute Progress

## Done
- **Phase 0**: Repo skeleton, Python 3.11 `.venv`, [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml), [app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py), model wrappers, live Ollama smoke checks passed across all 4 models.
- **Phase 1**: Core schemas ([app/core/models.py](file:///Users/sathwik/Development/new-project/app/core/models.py)), SQLite trace store ([app/core/traces.py](file:///Users/sathwik/Development/new-project/app/core/traces.py)), 9 VelaGrid docs, 100-query [eval/queries.jsonl](file:///Users/sathwik/Development/new-project/eval/queries.jsonl) + [eval/REVIEW.md](file:///Users/sathwik/Development/new-project/eval/REVIEW.md), graders ([eval/graders.py](file:///Users/sathwik/Development/new-project/eval/graders.py)), tuning baseline & failure audit ([eval/tuning_failures.md](file:///Users/sathwik/Development/new-project/eval/tuning_failures.md)).
- **Phase 2**: Restricted AST calculator ([app/tools/calculator.py](file:///Users/sathwik/Development/new-project/app/tools/calculator.py)), subprocess code runner ([app/tools/code_runner.py](file:///Users/sathwik/Development/new-project/app/tools/code_runner.py)), hybrid BM25 + FAISS retriever ([app/tools/retrieval.py](file:///Users/sathwik/Development/new-project/app/tools/retrieval.py)); 17 unit tests passed + tuning docs hit@3 = 10/10 (multi-doc 2/2).
- **Phase 3**:
  - Added estimator rule keywords, retrieval probe thresholds (`vector_threshold: 0.57`, `bm25_threshold: 4.5`), and difficulty cutoffs in [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml) and [app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py); added probe timing/score fields on `Estimate` ([app/core/models.py](file:///Users/sathwik/Development/new-project/app/core/models.py)).
  - Implemented Query-only rule-based complexity estimator ([app/router/estimator.py](file:///Users/sathwik/Development/new-project/app/router/estimator.py)) using corpus retrieval probe (zero eval-content keywords), initial graph builder ([app/router/graph.py](file:///Users/sathwik/Development/new-project/app/router/graph.py)), and resilient node executor ([app/router/executor.py](file:///Users/sathwik/Development/new-project/app/router/executor.py)).
  - Verified Phase 0–3 unit tests (`pytest -v`: 21 passed in 1.30s), 40/40 (100%) task-type accuracy on tuning split, and 12 unseen hand-written queries ([eval/check_phase3_tuning.py](file:///Users/sathwik/Development/new-project/eval/check_phase3_tuning.py)). Test split untouched.

## Broken / Blocked
- None.

## Next
- Phase 4: confidence checks (`app/confidence/checks.py`), diagnosis mapping (`app/confidence/diagnosis.py`), and diagnose-then-escalate controller (`app/router/controller.py`).
