# NeuroRoute

Adaptive inference routing (`SNH-AI-02`) that designs a per-query computation graph across local models and deterministic tools, checks confidence without relying solely on LLM self-ratings, diagnoses *why* weak answers fail, and escalates with only the targeted fix within latency and cost budgets.

---

## Problem & Core Idea: Diagnose, Then Escalate

Instead of running a heavyweight fixed pipeline (`retrieval + 7B model + verifier`) on every request, NeuroRoute routes each input through:

`Input -> Complexity Estimator -> Model/Tool Graph Generation -> Execution -> Confidence Check -> Diagnosis & Escalation / Termination`

When a step yields low confidence, NeuroRoute diagnoses the failure mode and appends only the targeted repair step (never repeating a failed action, capped at `max_steps = 4` and budget limits):

| Diagnosis | Action |
|---|---|
| `MISSING_FACTS` | Add hybrid retrieval (`BM25 + FAISS`), or expand to `top_k = 5` if already retrieved |
| `CALCULATION_ERROR` | Add restricted AST `calculator` tool; if already run or mismatched, escalate model tier |
| `CODE_FAILS_CHECKS` | One repair pass using the exact syntax/assertion error text, then escalate model tier |
| `UNSUPPORTED_CLAIM` | Regenerate strictly from retrieved evidence with `[source_doc]` citations, then verify |
| `LOW_AGREEMENT` / `MODEL_ERROR` | Escalate to the next model tier in `escalation_orders[task_type]` |
| `BUDGET_EXHAUSTED` | Stop immediately and return the best answer marked `low_confidence = true` |

### Budgets & Model Tiers ([config.yaml](file:///Users/sathwik/Development/new-project/config.yaml))
- **Models**: `small` (`qwen2.5:1.5b`, weight `1.0`), `medium` (`qwen2.5-coder:7b`, weight `4.0`), `verifier` (`llama3.2:3b`, weight `2.0`), `embeddings` (`nomic-embed-text`, weight `0.2`), `strong` (`enabled: false`, unset).
- **Budgets**: `fast` (`max_latency_ms: 4000`, `max_cost_units: 1200`, `threshold: 0.70`), `balanced` (`30000 ms`, `6000 units`, `0.80`), `careful` (`45000 ms`, `12000 units`, `0.90`).
- **High risk & careful budget**: Force verification (`VERIFY` via `llama3.2:3b`). Verifier `PASS` never overrides a failed deterministic check.
- **Cost units**: Computed as `model_weight * total_tokens`. Labelled throughout as relative token-weight **estimates**, not monetary cost.

---

## Architecture Diagram

```mermaid
flowchart TD
    IN["Input Query (+ optional image_path)"] --> EST["ComplexityEstimator (rules + corpus BM25/FAISS probe)"]
    EST -->|"task_type, difficulty, risk, probe metrics"| GB["GraphBuilder (initial nodes per task, risk, budget)"]
    GB --> EXEC["GraphExecutor (Model, Retrieve, AST Calc, Code Runner, OCR, Verifier)"]

    EXEC -->|"IMAGE and empty/unreadable OCR"| FAIL_OCR["Stop early: low_confidence=true, empty answer (NO_FURTHER_ACTION)"]
    EXEC -->|"Normal execution"| CONF["Confidence Checks (math calc, code example tests, docs grounding, agreement temp=0.7/seed=43)"]

    CONF -->|"OK and >= threshold and high-risk verified"| STOP_OK["Stop: CONFIDENCE_MET"]
    CONF -->|"Budget exhausted"| STOP_BUD["Stop: BUDGET_EXHAUSTED (low_confidence=true)"]
    CONF -->|"Max steps (4) reached"| STOP_STEPS["Stop: MAX_STEPS"]
    CONF -->|"No confidence improvement"| STOP_NOIMP["Stop: NO_IMPROVEMENT"]
    CONF -->|"No unattempted action left"| STOP_NFA["Stop: NO_FURTHER_ACTION / MODEL_ERROR"]

    CONF -->|"MISSING_FACTS"| ACT_RET["Add or expand BM25+FAISS retrieval"]
    CONF -->|"CALCULATION_ERROR"| ACT_CALC["Add AST calculator or escalate model"]
    CONF -->|"CODE_FAILS_CHECKS"| ACT_CODE["One repair using error text, then stronger model"]
    CONF -->|"UNSUPPORTED_CLAIM"| ACT_DOC["Regenerate grounded with citations + verify"]
    CONF -->|"LOW_AGREEMENT / MODEL_ERROR"| ACT_ESC["Escalate model tier via escalation_orders"]

    ACT_RET --> EXEC
    ACT_CALC --> EXEC
    ACT_CODE --> EXEC
    ACT_DOC --> EXEC
    ACT_ESC --> EXEC
```

---

## Problem-Statement Mapping

| Requirement | Implementation |
|---|---|
| Typed core data models & Trace schema | [app/core/models.py](file:///Users/sathwik/Development/new-project/app/core/models.py), [app/core/traces.py](file:///Users/sathwik/Development/new-project/app/core/traces.py) |
| Config, budgets, cost weights, escalation orders | [config.yaml](file:///Users/sathwik/Development/new-project/config.yaml), [app/core/config.py](file:///Users/sathwik/Development/new-project/app/core/config.py) |
| Model wrappers, latency & `load_duration` tracking | [app/models/base.py](file:///Users/sathwik/Development/new-project/app/models/base.py), [app/models/ollama.py](file:///Users/sathwik/Development/new-project/app/models/ollama.py), [app/models/openai_compat.py](file:///Users/sathwik/Development/new-project/app/models/openai_compat.py), [app/models/registry.py](file:///Users/sathwik/Development/new-project/app/models/registry.py) |
| Complexity Estimator (rules + corpus retrieval probe) | [app/router/estimator.py](file:///Users/sathwik/Development/new-project/app/router/estimator.py) |
| Model/Tool Graph Generation & dynamic node helpers | [app/router/graph.py](file:///Users/sathwik/Development/new-project/app/router/graph.py) |
| Execution Engine (resilient to timeouts & errors) | [app/router/executor.py](file:///Users/sathwik/Development/new-project/app/router/executor.py) |
| Deterministic & independent confidence checks | [app/confidence/checks.py](file:///Users/sathwik/Development/new-project/app/confidence/checks.py), [app/confidence/diagnosis.py](file:///Users/sathwik/Development/new-project/app/confidence/diagnosis.py) |
| Escalation & Termination Controller | [app/router/controller.py](file:///Users/sathwik/Development/new-project/app/router/controller.py) |
| Hybrid Retrieval (`rank-bm25` + `FAISS`) | [app/tools/retrieval.py](file:///Users/sathwik/Development/new-project/app/tools/retrieval.py) |
| Restricted AST Calculator (no `eval`) | [app/tools/calculator.py](file:///Users/sathwik/Development/new-project/app/tools/calculator.py) |
| Subprocess Code Runner (temp dir + timeout) | [app/tools/code_runner.py](file:///Users/sathwik/Development/new-project/app/tools/code_runner.py) |
| Local Tesseract OCR image extraction | [app/tools/ocr.py](file:///Users/sathwik/Development/new-project/app/tools/ocr.py) |
| FastAPI Server & SQLite trace persistence | [app/api/main.py](file:///Users/sathwik/Development/new-project/app/api/main.py) |
| Streamlit Dashboard (Live Query + Benchmark tabs) | [ui/dashboard.py](file:///Users/sathwik/Development/new-project/ui/dashboard.py) |
| 100-query Eval Set, Graders, Baselines, Oracle, Benchmark | [eval/queries.jsonl](file:///Users/sathwik/Development/new-project/eval/queries.jsonl), [eval/REVIEW.md](file:///Users/sathwik/Development/new-project/eval/REVIEW.md), [eval/graders.py](file:///Users/sathwik/Development/new-project/eval/graders.py), [eval/baselines.py](file:///Users/sathwik/Development/new-project/eval/baselines.py), [eval/benchmark.py](file:///Users/sathwik/Development/new-project/eval/benchmark.py) |

---

## Setup & Run Commands

### 1. Prerequisites
- Python 3.11 (`python3.11`)
- [Ollama](https://ollama.com/) running locally (`ollama serve`)
- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) on `PATH` (macOS: `brew install tesseract`)

### 2. Pull local models
```bash
ollama pull qwen2.5:1.5b
ollama pull qwen2.5-coder:7b
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

### 3. Create virtual environment & install dependencies
```bash
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

### 4. Run unit & integration tests
```bash
PYTHONPATH=. .venv/bin/pytest -v
```

### 5. Start the API and Dashboard
In terminal 1 (FastAPI):
```bash
PYTHONPATH=. .venv/bin/uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```
In terminal 2 (Streamlit):
```bash
PYTHONPATH=. .venv/bin/streamlit run ui/dashboard.py --server.port 8501
```
Open `http://127.0.0.1:8501`.

### 6. Demo & Benchmark commands
```bash
# Run the 3 non-eval demo queries (easy, docs, high-risk) twice each via FastAPI
PYTHONPATH=. .venv/bin/python -m eval.run_demo_queries

# Run the Phase 7 live OCR check across 4 image types
PYTHONPATH=. .venv/bin/python -m eval.check_phase7_ocr

# Benchmark results for the held-out 60-query test split are already saved in eval/results/.
# To reproduce on tuning or test:
PYTHONPATH=. .venv/bin/python -m eval.benchmark --split test
```

---

## Held-Out Test Split Results (`n = 60`)

> **Benchmark provenance:** All saved `test` benchmark results in `eval/results/` ([test_report.md](file:///Users/sathwik/Development/new-project/eval/results/test_report.md), [test_summary.json](file:///Users/sathwik/Development/new-project/eval/results/test_summary.json), [test_traces.jsonl](file:///Users/sathwik/Development/new-project/eval/results/test_traces.jsonl)) were generated from frozen git tag **`phase5-frozen-pre-test`** (`e523be2`), **before Phase 7 OCR was added**, with zero post-test tuning.
>
> **Oracle scope:** The Oracle selects the cheapest passing path per query from 9 static candidate paths (`always-small`, `small+calc`, `retrieval+small`, `retrieval+small+calc`, `always-medium`, `medium+calc`, `retrieval+medium`, `retrieval+medium+calc`, `fixed`; calculator paths run on `math` and `docs`). NeuroRoute can additionally take dynamic `repair:<tier>` and `regenerate_grounded` paths outside this static set.

### Overall Comparison (`test` split)

| System | Correct | Accuracy (95% Bootstrap CI) | Gap to Oracle | p50 / p95 Total (ms) | p50 / p95 Infer (ms) | Mean Est. Cost | Esc. Rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| `always-small` | 34/60 | 56.7% [43.3%, 70.0%] | +40.0 pp | 891 / 3879 | 877 / 3879 | 182.8 | n/a |
| `always-medium` | 37/60 | 61.7% [48.3%, 73.4%] | +35.0 pp | 7175 / 23190 | 7174 / 23189 | 831.8 | n/a |
| `retrieval+small` | 43/60 | 71.7% [60.0%, 83.3%] | +25.0 pp | 2528 / 8163 | 2526 / 8160 | 708.5 | n/a |
| `retrieval+medium` | 53/60 | 88.3% [80.0%, 95.0%] | +8.3 pp | 10686 / 34713 | 10685 / 34712 | 2836.3 | n/a |
| `fixed` | 53/60 | 88.3% [80.0%, 95.0%] | +8.3 pp | 12768 / 36443 | 12765 / 36440 | 4250.8 | n/a |
| `neuroroute` | 50/60 | 83.3% [73.3%, 91.7%] | +13.3 pp | 4478 / 34791 | 4278 / 33699 | 1249.7 | 46.7% |
| `oracle` | 58/60 | 96.7% [91.7%, 100.0%] | +0.0 pp | 1439 / 11452 | 1438 / 11450 | 565.0 | n/a |

### Per-Type Accuracy (`test` split)

| System | Math | Docs | Code | Chat |
|---|---:|---:|---:|---:|
| `always-small` | 12/15 (80.0%) | 0/15 (0.0%) | 8/15 (53.3%) | 14/15 (93.3%) |
| `always-medium` | 14/15 (93.3%) | 0/15 (0.0%) | 13/15 (86.7%) | 10/15 (66.7%) |
| `retrieval+small` | 11/15 (73.3%) | 11/15 (73.3%) | 8/15 (53.3%) | 13/15 (86.7%) |
| `retrieval+medium` | 13/15 (86.7%) | 12/15 (80.0%) | 14/15 (93.3%) | 14/15 (93.3%) |
| `fixed` | 13/15 (86.7%) | 12/15 (80.0%) | 14/15 (93.3%) | 14/15 (93.3%) |
| `neuroroute` | 14/15 (93.3%) | 11/15 (73.3%) | 13/15 (86.7%) | 12/15 (80.0%) |
| `oracle` | 15/15 (100.0%) | 14/15 (93.3%) | 15/15 (100.0%) | 14/15 (93.3%) |

- **Oracle unsolved queries (`2`)**: `docs_015`, `chat_019`.
- **Confidence calibration (`neuroroute`)**: `high (>=0.80)` = **39/44 (88.6%)**, `low (<0.50)` = **11/16 (68.8%)**.

---

## Limitations (Reported Plainly)

1. **Lower accuracy than the fixed pipeline (`50/60` vs `53/60`):** NeuroRoute trails `fixed` and `retrieval+medium` by **5.0 percentage points** overall (`83.3%` vs `88.3%`), even while cutting mean estimated cost by **3.4x** (`1249.7` vs `4250.8`) and p50 latency by **2.9x** (`4.5 s` vs `12.8 s`). In particular, escalating uncertain `chat` queries (`chat_019`, `chat_024`) to `qwen2.5-coder:7b` lowered `chat` accuracy (`12/15` vs `always-small` `14/15`) because the 7B model is coding-specialized.
2. **5 wrong answers marked high confidence (`test` split):**
   - `docs_015` (`conf=0.94`): missed required `eu-central-vela` term.
   - `docs_018` (`conf=0.94`): failed to compute `25,200` accurately.
   - `code_016` (`conf=0.90`): passed visible `example_tests` after `repair:small -> escalate:medium`, failed a hidden edge-case test.
   - `chat_019` (`conf=0.86`): escalated to `medium`, which confidently gave `git checkout -b` instead of `git switch -c`.
   - `chat_024` (`conf=0.86`): escalated to `medium`, which missed `ECDHE`.
3. **Small, self-made evaluation set:** 100 queries total (`40` tuning, `60` test) across 9 synthetic documents for one fictional company (`VelaGrid Systems`).
4. **Fixed retrieval probe thresholds can miss paraphrases:** Corpus detection in `ComplexityEstimator` uses fixed `vector_threshold` (`0.68`) and `bm25_threshold` (`5.0` / `10.0`); paraphrased docs queries without matching corpus terms can miss retrieval (as observed when phrasing `"beyond the Growth plan quota"` instead of `"VelaGrid substation overage fee"`).
5. **Estimated cost units, not money:** Cost is computed from configured per-model token weights (`weight * tokens`), not real API billing or energy consumption.
6. **Code runner is not a real sandbox:** [app/tools/code_runner.py](file:///Users/sathwik/Development/new-project/app/tools/code_runner.py) runs generated Python in a subprocess inside a temporary directory with a timeout; it does not isolate network, syscalls, or memory via containers/seccomp.
7. **OCR only — no visual understanding or audio:** Image queries use local Tesseract text extraction ([app/tools/ocr.py](file:///Users/sathwik/Development/new-project/app/tools/ocr.py)) added after the frozen Phase 5 benchmark. Photos, diagrams, charts, spatial reasoning, and audio inputs are not supported.
8. **No strong external API model configured:** `models.strong.enabled` is `false`; all local runs stop at `medium` (`qwen2.5-coder:7b`) + `verifier` (`llama3.2:3b`).

---

## Live Demo

See [DEMO.md](file:///Users/sathwik/Development/new-project/DEMO.md) for the 3-minute live demo script (easy, docs, high-risk, and OCR image flows) and prepared judge Q&A.
