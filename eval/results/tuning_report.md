# NeuroRoute Benchmark Report (`tuning` split)

## Oracle Scope & Methodology
- **Oracle candidate paths (9)**: `always-small`, `small+calc`, `retrieval+small`, `retrieval+small+calc`, `always-medium`, `medium+calc`, `retrieval+medium`, `retrieval+medium+calc`, `fixed` (calculator paths run on `math` and `docs` queries).
- **Note**: NeuroRoute can also execute dynamic code-repair (`repair:<tier>`) and grounded-regeneration (`regenerate_grounded`) paths outside the static Oracle candidate list.
- **Latency accounting**: All baselines and NeuroRoute were warmed up first, static Oracle paths were grouped by model tier to reduce Ollama model swapping, and NeuroRoute ran sequentially end-to-end with real probe, verifier, repair, and escalation latencies (no cached latency). Both total latency and inference-only latency (`total - load_duration`) are reported.
- **Cost units**: Relative estimates (`model_weight * total_tokens`), not monetary currency.

## Overall Comparison

| System | Correct | Accuracy (95% Bootstrap CI) | Gap to Oracle | p50 / p95 Total (ms) | p50 / p95 Infer (ms) | Mean Est. Cost | Esc. Rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| `always-small` | 26/40 | 65.0% [50.0%, 80.0%] | +32.5 pp | 445 / 2385 | 408 / 2384 | 153.4 | n/a |
| `always-medium` | 30/40 | 75.0% [60.0%, 87.5%] | +22.5 pp | 6988 / 16441 | 6988 / 16441 | 745.9 | n/a |
| `retrieval+small` | 31/40 | 77.5% [65.0%, 90.0%] | +20.0 pp | 1843 / 4160 | 1841 / 4159 | 673.1 | n/a |
| `retrieval+medium` | 39/40 | 97.5% [92.5%, 100.0%] | +0.0 pp | 10443 / 29845 | 10441 / 29844 | 2768.7 | n/a |
| `fixed` | 39/40 | 97.5% [92.5%, 100.0%] | +0.0 pp | 14022 / 34455 | 14018 / 34311 | 4137.6 | n/a |
| `neuroroute` | 34/40 | 85.0% [72.5%, 95.0%] | +12.5 pp | 2728 / 25433 | 2574 / 22482 | 886.3 | 27.5% |
| `oracle` | 39/40 | 97.5% [92.5%, 100.0%] | +0.0 pp | 1225 / 16498 | 1179 / 16498 | 458.9 | n/a |

## Per-Type Accuracy

| System | Math | Docs | Code | Chat |
|---|---:|---:|---:|---:|
| `always-small` | 7/10 (70.0%) | 1/10 (10.0%) | 8/10 (80.0%) | 10/10 (100.0%) |
| `always-medium` | 10/10 (100.0%) | 1/10 (10.0%) | 9/10 (90.0%) | 10/10 (100.0%) |
| `retrieval+small` | 7/10 (70.0%) | 8/10 (80.0%) | 7/10 (70.0%) | 9/10 (90.0%) |
| `retrieval+medium` | 10/10 (100.0%) | 10/10 (100.0%) | 9/10 (90.0%) | 10/10 (100.0%) |
| `fixed` | 10/10 (100.0%) | 10/10 (100.0%) | 9/10 (90.0%) | 10/10 (100.0%) |
| `neuroroute` | 8/10 (80.0%) | 8/10 (80.0%) | 8/10 (80.0%) | 10/10 (100.0%) |
| `oracle` | 10/10 (100.0%) | 10/10 (100.0%) | 9/10 (90.0%) | 10/10 (100.0%) |

## Oracle Unsolved Queries
- Queries where **none** of the 9 static Oracle paths passed: **1** -> `['code_003']`
- Queries where **NeuroRoute passed while static Oracle failed**: **0** -> `[]`

## NeuroRoute Confidence Quality

| Confidence Bucket | Correct | Total | Accuracy |
|---|---:|---:|---:|
| `high (>=0.80)` | 33 | 35 | 94.3% |
| `medium (0.50-0.79)` | 0 | 0 | n/a |
| `low (<0.50)` | 1 | 5 | 20.0% |

### Wrong Answers Marked High Confidence (2)
- **`code_003`** (code): conf=0.9, stop=`CONFIDENCE_MET`, path=`[model:small -> tool:code_runner -> model:small -> tool:code_runner -> model:medium -> tool:code_runner]`, escalations=`['repair:small', 'escalate:medium']`, grader=`AssertionError`
- **`code_004`** (code): conf=0.95, stop=`CONFIDENCE_MET`, path=`[model:small -> tool:code_runner -> verify:verifier]`, escalations=`[]`, grader=`IndexError: list index out of range`