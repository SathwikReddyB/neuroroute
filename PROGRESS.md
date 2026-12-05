# NeuroRoute Progress

## Done
- **Phase 0**: Repo skeleton, Python 3.11 `.venv`, [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml), [app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py), model wrappers, live Ollama smoke checks passed across all 4 models.
- **Phase 1**: Core schemas ([app/core/models.py](file:///Users/sathwik/Development/new-project/app/core/models.py)), SQLite trace store ([app/core/traces.py](file:///Users/sathwik/Development/new-project/app/core/traces.py)), 9 VelaGrid docs, 100-query [eval/queries.jsonl](file:///Users/sathwik/Development/new-project/eval/queries.jsonl) + [eval/REVIEW.md](file:///Users/sathwik/Development/new-project/eval/REVIEW.md), graders ([eval/graders.py](file:///Users/sathwik/Development/new-project/eval/graders.py)), tuning baseline & failure audit ([eval/tuning_failures.md](file:///Users/sathwik/Development/new-project/eval/tuning_failures.md)).
- **Phase 2**: Restricted AST calculator ([app/tools/calculator.py](file:///Users/sathwik/Development/new-project/app/tools/calculator.py)), subprocess code runner ([app/tools/code_runner.py](file:///Users/sathwik/Development/new-project/app/tools/code_runner.py)), hybrid BM25 + FAISS retriever ([app/tools/retrieval.py](file:///Users/sathwik/Development/new-project/app/tools/retrieval.py)); 17 tests passed + tuning docs hit@3 = 10/10.
- **Phase 3**: Rule-based estimator with corpus probe ([app/router/estimator.py](file:///Users/sathwik/Development/new-project/app/router/estimator.py)), initial graph builder ([app/router/graph.py](file:///Users/sathwik/Development/new-project/app/router/graph.py)), resilient executor ([app/router/executor.py](file:///Users/sathwik/Development/new-project/app/router/executor.py)); 40/40 tuning estimator accuracy.
- **Phase 4**:
  - Confidence checks ([app/confidence/checks.py](file:///Users/sathwik/Development/new-project/app/confidence/checks.py)) and diagnosis dispatcher ([app/confidence/diagnosis.py](file:///Users/sathwik/Development/new-project/app/confidence/diagnosis.py)): dual-calc math verification, example-test-only code checks (capped `< 0.90` when no example tests), docs citation/grounding/refusal checks, and independent agreement sampling (`temp=0.7, seed=43`). Verifier never overrides failed deterministic checks.
  - Diagnose-then-escalate controller ([app/router/controller.py](file:///Users/sathwik/Development/new-project/app/router/controller.py)) enforcing non-repeating actions, max 4 escalation steps, budget limits, and high-risk verification.
  - Refined `high_risk_keywords` (removed standalone `"sla"`), fixed hyphenated token regex (`AES-256-GCM`, `INC-2025-0914`), and tuned `balanced`/`careful` limits in [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml) on tuning split only.
  - Verified all unit tests (`pytest -v`: 23 passed in 1.64s, covering every diagnosis and stop reason), 0/7 near-topic general queries triggering retrieval, and 40-query tuning check ([eval/check_phase4_tuning.py](file:///Users/sathwik/Development/new-project/eval/check_phase4_tuning.py)): **35/40 (87.5%)** accuracy, 27.5% escalations, 4287.3ms mean latency, 2 high-confidence edge-case code misses logged with traces. Test split untouched.

## Broken / Blocked
- None.

## Next
- Phase 5: baselines (`always-small`, `always-medium`, `fixed`), grouped cheapest-correct Oracle, replay cache, full test-split benchmark runner, metrics tables, and charts.
