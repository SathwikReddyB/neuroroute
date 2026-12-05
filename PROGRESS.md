# NeuroRoute Progress

## Done
- **Phase 0**: Repo skeleton, Python 3.11 `.venv`, [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml), [app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py), model wrappers, live Ollama smoke checks passed across all 4 models.
- **Phase 1**: Core schemas ([app/core/models.py](file:///Users/sathwik/Development/new-project/app/core/models.py)), SQLite trace store ([app/core/traces.py](file:///Users/sathwik/Development/new-project/app/core/traces.py)), 9 VelaGrid docs, 100-query [eval/queries.jsonl](file:///Users/sathwik/Development/new-project/eval/queries.jsonl) + [eval/REVIEW.md](file:///Users/sathwik/Development/new-project/eval/REVIEW.md), graders ([eval/graders.py](file:///Users/sathwik/Development/new-project/eval/graders.py)), tuning baseline & failure audit ([eval/tuning_failures.md](file:///Users/sathwik/Development/new-project/eval/tuning_failures.md)).
- **Phase 2**: Restricted AST calculator, subprocess code runner, hybrid BM25 + FAISS retriever; 17 unit tests passed + tuning docs hit@3 = 10/10.
- **Phase 3**: Rule-based estimator with corpus probe, initial graph builder, resilient executor; 40/40 tuning estimator accuracy.
- **Phase 4**: Confidence checks, diagnosis dispatcher, diagnose-then-escalate controller; 23 unit tests passed.
- **Phase 5**: Baselines, 9-path static Oracle, frozen 60-query `test` benchmark run once (`e523be2` tagged `phase5-frozen-pre-test`, results saved in `eval/results/`): `neuroroute` 50/60 (83.3%) vs `always-small` 56.7%, `always-medium` 61.7%, `fixed` 88.3%, `oracle` 96.7%, at 3.4x lower cost and 2.9x faster p50 latency than `fixed`.
- **Phase 6**: FastAPI server ([app/api/main.py](file:///Users/sathwik/Development/new-project/app/api/main.py)), Streamlit dashboard ([ui/dashboard.py](file:///Users/sathwik/Development/new-project/ui/dashboard.py)), API/offline tests, and 3 non-eval demo queries run twice each.
- **Phase 7**: Tesseract OCR image input ([app/tools/ocr.py](file:///Users/sathwik/Development/new-project/app/tools/ocr.py)), image-only unreadable guardrails, `POST /query/image`, dashboard image upload; 31 tests passed + 4 live image checks passed.
- **Phase 8**:
  - Completed [README.md](file:///Users/sathwik/Development/new-project/README.md) with problem statement, diagnose-then-escalate design, Mermaid architecture diagram, requirement-to-file table, setup/run commands, saved test results (`phase5-frozen-pre-test`), and all honest limitations.
  - Created [DEMO.md](file:///Users/sathwik/Development/new-project/DEMO.md) with 3-minute live walkthrough (easy, docs, high-risk, OCR image, benchmark) and likely judge Q&A.
  - Verified clean git clone in `/tmp/neuroroute_clean_check` with a fresh Python 3.11 `.venv`: `pip install -r requirements.txt` succeeded, `pytest -v` passed **31/31**, and both `uvicorn` (`127.0.0.1:8000`) and `streamlit` (`127.0.0.1:8501`) started cleanly and returned HTTP 200 across `/health`, `/benchmark`, `/query`, and the dashboard UI.
  - Verified zero `.env`, secrets, or `.db`/`.sqlite` files are committed in git (`git ls-files`).

## Broken / Blocked
- None.

## Next
- Ready for live hackathon demo!
