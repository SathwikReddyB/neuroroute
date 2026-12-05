# NeuroRoute — 3-Minute Live Demo Script

## Before Stepping Up
1. Ensure Ollama is running with `qwen2.5:1.5b`, `qwen2.5-coder:7b`, `llama3.2:3b`, and `nomic-embed-text`.
2. Start FastAPI and Streamlit:
   ```bash
   PYTHONPATH=. .venv/bin/uvicorn app.api.main:app --host 127.0.0.1 --port 8000
   PYTHONPATH=. .venv/bin/streamlit run ui/dashboard.py --server.port 8501
   ```
3. Open `http://127.0.0.1:8501` in the browser. (Optional warm-up: run `PYTHONPATH=. .venv/bin/python -m eval.run_demo_queries` beforehand so models are loaded in RAM.)

---

## Walkthrough (3 Minutes)

### 0:00–0:35 — 1. Easy Query (Fast Small-Model Path)
- Click **"Easy (small model only)"** or type:
  > `What is the chemical symbol for potassium?`
- Budget: `balanced`. Click **Run NeuroRoute**.
- **Point out to judges:**
  - Estimator ran the retrieval probe (~10 ms), saw cosine similarity below threshold, classified as `chat` (`risk=low`), and did **not** trigger retrieval.
  - Execution ran `model:small` + independent second sample (`temp=0.7, seed=43`), agreed on `K` (`conf=0.86`), and stopped at `CONFIDENCE_MET` in ~250 ms without touching the 7B model.

### 0:35–1:15 — 2. Docs Query (Retrieval Grounding & Citations)
- Click **"Docs (corpus retrieval)"** or type:
  > `What is the VelaGrid substation overage fee per month on the Growth plan?`
- Budget: `balanced`. Click **Run NeuroRoute**.
- **Point out to judges:**
  - Corpus retrieval probe matched `02_pricing_and_plans.md` -> graph started with `retrieve:bm25_faiss -> model:small`.
  - Without retrieval, `small` and `medium` scored `0/15` on `test` docs; with retrieval, `small` answers `$18 per additional substation per month` (`conf=0.83`) in ~0.4–1.0 s.

### 1:15–2:00 — 3. High-Risk Query (Diagnosis -> Escalation -> Forced Verification)
- Click **"High-risk (calculator + verify)"** or type:
  > `A child weighing 28 kg needs 15 mg/kg/day of a medication split into 3 equal doses. How many mg is each single dose?`
- Budget: `balanced`. Click **Run NeuroRoute**.
- **Point out to judges:**
  - Estimator flagged `risk=high` (`mg/kg`, `dose`) and numeric calculation signals.
  - Step-by-step trace shows **diagnosis-driven escalation**: `small` disagreed with the AST calculator (`CALCULATION_ERROR`, score `0.20`), so NeuroRoute escalated to `medium`, matched the AST calculator (`140 mg`, score `0.92`), and forced `verify:verifier` (`llama3.2:3b`), finishing with `conf=0.96` (`CONFIDENCE_MET`).

### 2:00–2:30 — 4. Image OCR & Honest Refusal
- Upload a **math image** (e.g. `Calculate: (48 + 12) * 7 - 35`) -> `ocr:tesseract` extracts the text, `add_calculator` + `medium` resolve `385` (`conf=0.92`).
- Upload a **blank image or photo without text** -> OCR detects empty/unreadable text and **stops immediately** with a red error and `low_confidence=True` warning instead of letting the LLM hallucinate an answer.

### 2:30–3:00 — 5. Benchmark Comparison Tab
- Switch to **Benchmark Comparison** (loads frozen `eval/results/test_summary.json`, `n=60`).
- **Point out to judges:**
  - NeuroRoute (`83.3%`) beats `always-small` (`56.7%`, `+26.6 pp`) and `always-medium` (`61.7%`, `+21.6 pp`), cuts estimated cost **3.4x** and p50 latency **2.9x** vs `fixed` (`88.3%`), and beats `fixed` on `math` (`93.3%` vs `86.7%`).
  - Explicitly highlight the honest limitations: trails `fixed` by `5.0 pp` overall (`50/60` vs `53/60`) and had `5` high-confidence wrong answers (shown right below the calibration chart).

---

## Likely Judge Questions & Honest Answers

1. **Why did NeuroRoute score 83.3% (`50/60`) while the fixed pipeline scored 88.3% (`53/60`)?**
   - On `chat`, our agreement check escalated two uncertain queries (`chat_019`, `chat_024`) from `qwen2.5:1.5b` to `qwen2.5-coder:7b` (`medium`). Because `qwen2.5-coder:7b` is tuned for code, it actually scored worse on general trivia (`10/15` vs `14/15` on `small`), giving the same wrong answer consistently (`conf=0.86`). The upside is `3.4x` lower cost (`1249.7` vs `4250.8` est. units) and `2.9x` faster median latency (`4.5s` vs `12.8s`).
2. **How did you prevent data leakage or tuning on the test set?**
   - `Query` uses Pydantic `extra="forbid"` and a metadata validator that blocks gold answers and hidden tests (`tests/test_schemas_and_graders.py`), and `app/` never imports `eval/` (`tests/test_router_graph.py`). The 100 queries were split `40 tuning / 60 test`, code/prompts/config were frozen and tagged (`phase5-frozen-pre-test`) before running the 60 test queries once, and no tuning happened afterward.
3. **Why don't you just ask the LLM "how confident are you (0–10)?"**
   - Small local models are badly calibrated when rating themselves. NeuroRoute uses task-grounded checks: AST calculator cross-checking for math, syntax + visible example tests for code, citation/token grounding for docs, and independent second sampling (`temp=0.7, seed=43`) for chat. A verifier `PASS` can never override a failed deterministic check.
4. **Isn't running LLM-generated Python code unsafe?**
   - Yes, a subprocess in a temporary directory with a timeout is **not** a production OS/container sandbox. We document that clearly in `README.md` and run math expressions separately through a restricted AST evaluator that blocks imports, attribute access, and huge exponents.
5. **Why does the docs detector miss some paraphrases?**
   - Our corpus probe uses fixed BM25 and FAISS cosine similarity thresholds (`0.68 / 5.0` and `0.59 / 10.0`) tuned to avoid false retrieval on general tech questions (SSH ports, AWS S3 SLA, AES encryption). Paraphrases with low lexical/semantic overlap can fall below threshold; when that happens, low agreement lowers confidence rather than pretending certainty.
6. **What do "cost units" mean — is that dollars?**
   - No. Cost units are relative estimates (`model_weight * total_tokens`) defined in `config.yaml` (`small=1.0`, `verifier=2.0`, `medium=4.0`) to compare token-weighted compute across local models fairly.
7. **Does image upload understand photos or audio?**
   - No. It uses local Tesseract OCR for text extraction only, added in Phase 7 after the frozen benchmark. Blank images and photos without text trigger a low-confidence refusal with no model guessing.
