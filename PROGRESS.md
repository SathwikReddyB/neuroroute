# NeuroRoute Progress

## Done
- **Phase 0**: Repo skeleton, Python 3.11 `.venv`, [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml), [app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py), model wrappers, live Ollama smoke checks passed across all 4 models.
- **Phase 1**: Core schemas ([app/core/models.py](file:///Users/sathwik/Development/new-project/app/core/models.py)), SQLite trace store ([app/core/traces.py](file:///Users/sathwik/Development/new-project/app/core/traces.py)), 9 VelaGrid docs, 100-query [eval/queries.jsonl](file:///Users/sathwik/Development/new-project/eval/queries.jsonl) + [eval/REVIEW.md](file:///Users/sathwik/Development/new-project/eval/REVIEW.md), graders ([eval/graders.py](file:///Users/sathwik/Development/new-project/eval/graders.py)), tuning baseline & failure audit ([eval/tuning_failures.md](file:///Users/sathwik/Development/new-project/eval/tuning_failures.md)).
- **Phase 2**: Restricted AST calculator, subprocess code runner, hybrid BM25 + FAISS retriever; 17 unit tests passed + tuning docs hit@3 = 10/10.
- **Phase 3**: Rule-based estimator with corpus probe, initial graph builder, resilient executor; 40/40 tuning estimator accuracy.
- **Phase 4**: Confidence checks, diagnosis dispatcher, diagnose-then-escalate controller; 23 unit tests passed.
- **Phase 5**: Baselines, 9-path static Oracle, frozen 60-query `test` benchmark run once (`e523be2` tagged `phase5-frozen-pre-test`, results saved in `eval/results/`): `neuroroute` 50/60 (83.3%) vs `always-small` 56.7%, `always-medium` 61.7%, `fixed` 88.3%, `oracle` 96.7%, at 3.4x lower cost and 2.9x faster p50 latency than `fixed`.
- **Phase 6**: FastAPI server ([app/api/main.py](file:///Users/sathwik/Development/new-project/app/api/main.py)), Streamlit dashboard ([ui/dashboard.py](file:///Users/sathwik/Development/new-project/ui/dashboard.py)), API/offline tests, and 3 non-eval demo queries run twice each.
- **Phase 7**:
  - Implemented Tesseract OCR wrapper ([app/tools/ocr.py](file:///Users/sathwik/Development/new-project/app/tools/ocr.py)) with empty/unreadable output detection (`mean_confidence` + token check).
  - Limited router/confidence edits strictly to `TaskType.IMAGE` (text-only behavior untouched; strong model remains unset): stops before model guessing on unreadable images with `low_confidence=True`, and routes math images to calculator verification.
  - Added `POST /query/image` in [app/api/main.py](file:///Users/sathwik/Development/new-project/app/api/main.py) and image upload in [ui/dashboard.py](file:///Users/sathwik/Development/new-project/ui/dashboard.py).
  - Updated [README.md](file:///Users/sathwik/Development/new-project/README.md) noting OCR-only multimodal scope (no vision/audio) and `phase5-frozen-pre-test` benchmark provenance.
  - Verified unit tests (`pytest -v`: 31 passed in 14.03s) and live OCR check ([eval/check_phase7_ocr.py](file:///Users/sathwik/Development/new-project/eval/check_phase7_ocr.py)) across clear text, math, blank, and no-text photo images.

## Broken / Blocked
- None.

## Next
- Phase 8: Complete [README.md](file:///Users/sathwik/Development/new-project/README.md), architecture diagram, and clean-setup demo script verification.
