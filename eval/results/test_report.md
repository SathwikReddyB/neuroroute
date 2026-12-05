# NeuroRoute Benchmark Report (`test` split)

## Oracle Scope & Methodology
- **Oracle candidate paths (9)**: `always-small`, `small+calc`, `retrieval+small`, `retrieval+small+calc`, `always-medium`, `medium+calc`, `retrieval+medium`, `retrieval+medium+calc`, `fixed` (calculator paths run on `math` and `docs` queries).
- **Note**: NeuroRoute can also execute dynamic code-repair (`repair:<tier>`) and grounded-regeneration (`regenerate_grounded`) paths outside the static Oracle candidate list.
- **Latency accounting**: All baselines and NeuroRoute were warmed up first, static Oracle paths were grouped by model tier to reduce Ollama model swapping, and NeuroRoute ran sequentially end-to-end with real probe, verifier, repair, and escalation latencies (no cached latency). Both total latency and inference-only latency (`total - load_duration`) are reported.
- **Cost units**: Relative estimates (`model_weight * total_tokens`), not monetary currency.

## Overall Comparison

| System | Correct | Accuracy (95% Bootstrap CI) | Gap to Oracle | p50 / p95 Total (ms) | p50 / p95 Infer (ms) | Mean Est. Cost | Esc. Rate |
|---|---:|---:|---:|---:|---:|---:|---:|
| `always-small` | 34/60 | 56.7% [43.3%, 70.0%] | +40.0 pp | 891 / 3879 | 877 / 3879 | 182.8 | n/a |
| `always-medium` | 37/60 | 61.7% [48.3%, 73.4%] | +35.0 pp | 7175 / 23190 | 7174 / 23189 | 831.8 | n/a |
| `retrieval+small` | 43/60 | 71.7% [60.0%, 83.3%] | +25.0 pp | 2528 / 8163 | 2526 / 8160 | 708.5 | n/a |
| `retrieval+medium` | 53/60 | 88.3% [80.0%, 95.0%] | +8.3 pp | 10686 / 34713 | 10685 / 34712 | 2836.3 | n/a |
| `fixed` | 53/60 | 88.3% [80.0%, 95.0%] | +8.3 pp | 12768 / 36443 | 12765 / 36440 | 4250.8 | n/a |
| `neuroroute` | 50/60 | 83.3% [73.3%, 91.7%] | +13.3 pp | 4478 / 34791 | 4278 / 33699 | 1249.7 | 46.7% |
| `oracle` | 58/60 | 96.7% [91.7%, 100.0%] | +0.0 pp | 1439 / 11452 | 1438 / 11450 | 565.0 | n/a |

## Per-Type Accuracy

| System | Math | Docs | Code | Chat |
|---|---:|---:|---:|---:|
| `always-small` | 12/15 (80.0%) | 0/15 (0.0%) | 8/15 (53.3%) | 14/15 (93.3%) |
| `always-medium` | 14/15 (93.3%) | 0/15 (0.0%) | 13/15 (86.7%) | 10/15 (66.7%) |
| `retrieval+small` | 11/15 (73.3%) | 11/15 (73.3%) | 8/15 (53.3%) | 13/15 (86.7%) |
| `retrieval+medium` | 13/15 (86.7%) | 12/15 (80.0%) | 14/15 (93.3%) | 14/15 (93.3%) |
| `fixed` | 13/15 (86.7%) | 12/15 (80.0%) | 14/15 (93.3%) | 14/15 (93.3%) |
| `neuroroute` | 14/15 (93.3%) | 11/15 (73.3%) | 13/15 (86.7%) | 12/15 (80.0%) |
| `oracle` | 15/15 (100.0%) | 14/15 (93.3%) | 15/15 (100.0%) | 14/15 (93.3%) |

## Oracle Unsolved Queries
- Queries where **none** of the 9 static Oracle paths passed: **2** -> `['docs_015', 'chat_019']`
- Queries where **NeuroRoute passed while static Oracle failed**: **0** -> `[]`

## NeuroRoute Confidence Quality

| Confidence Bucket | Correct | Total | Accuracy |
|---|---:|---:|---:|
| `high (>=0.80)` | 39 | 44 | 88.6% |
| `medium (0.50-0.79)` | 0 | 0 | n/a |
| `low (<0.50)` | 11 | 16 | 68.8% |

### Wrong Answers Marked High Confidence (5)
- **`docs_015`** (docs): conf=0.94, stop=`CONFIDENCE_MET`, path=`[retrieve:bm25_faiss -> model:small -> verify:verifier]`, escalations=`[]`, grader=`Missing required terms: [['eu-central-vela']]`
- **`docs_018`** (docs): conf=0.94, stop=`CONFIDENCE_MET`, path=`[retrieve:bm25_faiss -> model:small -> tool:calculator -> verify:verifier]`, escalations=`[]`, grader=`Missing expected answer '25200'`
- **`code_016`** (code): conf=0.9, stop=`CONFIDENCE_MET`, path=`[model:small -> tool:code_runner -> model:small -> tool:code_runner -> model:medium -> tool:code_runner]`, escalations=`['repair:small', 'escalate:medium']`, grader=`AssertionError`
- **`chat_019`** (chat): conf=0.86, stop=`CONFIDENCE_MET`, path=`[model:small -> model:small -> model:medium -> model:medium]`, escalations=`['escalate:medium']`, grader=`Missing expected answer 'git switch -c'`
- **`chat_024`** (chat): conf=0.86, stop=`CONFIDENCE_MET`, path=`[model:small -> model:small -> model:medium -> model:medium]`, escalations=`['escalate:medium']`, grader=`Missing expected answer 'ECDHE'`