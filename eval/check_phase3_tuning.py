"""Phase 3 check: estimator confusion matrix on tuning split + 12 unseen hand-written queries."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from app.core.config import load_config
from app.core.models import BudgetMode, Query
from app.models.registry import build_registry
from app.router.estimator import ComplexityEstimator
from app.router.executor import GraphExecutor
from app.router.graph import build_initial_graph
from app.tools.retrieval import HybridRetriever
from eval.schemas import EvalCase


QUERIES_PATH = Path(__file__).resolve().parent / "queries.jsonl"

UNSEEN_12_QUERIES: list[tuple[str, Query]] = [
    ("easy_chat_1", Query(text="Which planet is known as the Red Planet?", budget=BudgetMode.FAST)),
    ("easy_chat_2", Query(text="What does CPU stand for in computing?", budget=BudgetMode.BALANCED)),
    ("non_corpus_tech", Query(text="What is the SLA uptime guarantee of Amazon S3 Standard?", budget=BudgetMode.BALANCED)),
    ("easy_math", Query(text="Compute 48 + 79.", budget=BudgetMode.FAST)),
    ("hard_math_calc", Query(text="A factory makes 145 widgets per hour for 8 hours, then discards 12% as defective. How many good widgets remain?", budget=BudgetMode.BALANCED)),
    ("high_risk_math", Query(text="A prescription specifies 15 mg/kg daily divided into 3 doses for a 60 kg patient. What is each single dose in mg?", budget=BudgetMode.BALANCED)),
    ("code_easy", Query(text="Write a Python function `square_all(nums: list[int]) -> list[int]` returning the square of each integer.", example_tests=["assert square_all([2, -3]) == [4, 9]"], budget=BudgetMode.BALANCED)),
    ("code_hard", Query(text="Write a Python function `count_words(text: str) -> int` counting whitespace-separated words. Edge cases: empty string returns 0.", example_tests=["assert count_words('  hi  there ') == 2", "assert count_words('') == 0"], budget=BudgetMode.CAREFUL)),
    ("docs_pricing", Query(text="How much do extra substations cost per month beyond the included quota on Growth?", budget=BudgetMode.BALANCED)),
    ("docs_security", Query(text="Where are European customer telemetry records stored, and what cipher encrypts them at rest?", budget=BudgetMode.BALANCED)),
    ("docs_hardware", Query(text="What local diagnostic IP address and temperature range apply to the edge gateway hardware?", budget=BudgetMode.BALANCED)),
    ("careful_chat", Query(text="Explain in one sentence why HTTPS uses both asymmetric and symmetric encryption.", budget=BudgetMode.CAREFUL)),
]


def run_phase3_check() -> int:
    cfg = load_config()
    registry = build_registry(cfg)
    registry.embeddings.warmup()
    registry.get_chat("small").warmup()
    registry.get_chat("verifier").warmup()

    retriever = HybridRetriever(registry.embeddings)
    retriever.build_index()
    estimator = ComplexityEstimator(cfg, retriever=retriever)
    executor = GraphExecutor(registry, retriever=retriever)

    # 1. Tuning split confusion matrix (40 queries only; never touch test!)
    cases = [
        EvalCase.model_validate_json(line)
        for line in QUERIES_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    tuning = [c for c in cases if c.split == "tuning"]
    assert len(tuning) == 40

    matrix: dict[str, Counter[str]] = defaultdict(Counter)
    correct = 0
    misclassified: list[tuple[str, str, str, list[str]]] = []

    for case in tuning:
        q = case.to_query()
        est = estimator.estimate(q)
        pred = est.task_type.value
        matrix[case.task_type][pred] += 1
        if pred == case.task_type:
            correct += 1
        else:
            misclassified.append((case.query_id, case.task_type, pred, est.reasons))

    print(f"=== Tuning Split Estimator Accuracy: {correct}/{len(tuning)} ({correct / len(tuning):.1%}) ===")
    labels = ("math", "docs", "code", "chat")
    header = "actual \\ pred | " + " | ".join(f"{l:>4}" for l in labels)
    print(header)
    print("-" * len(header))
    for actual in labels:
        row = " | ".join(f"{matrix[actual][p]:>4}" for p in labels)
        print(f"{actual:>13} | {row}")

    if misclassified:
        print("\nMisclassified tuning items:")
        for qid, actual, pred, reasons in misclassified:
            print(f"  - {qid}: actual={actual}, pred={pred}, reasons={reasons}")

    # 2. 12 new hand-written queries not in eval
    print("\n=== 12 Unseen Hand-Written Queries (Estimator -> Graph -> Executor) ===")
    for tag, query in UNSEEN_12_QUERIES:
        est = estimator.estimate(query)
        graph = build_initial_graph(query, est, cfg)
        trace = executor.execute_graph(query, est, graph)
        path_str = " -> ".join(f"{n.node_type.value}:{n.target}" for n in trace.nodes)
        print(
            f"[{tag}] type={est.task_type.value} diff={est.difficulty} risk={est.risk.value} "
            f"| path=[{path_str}] | probe_ms={est.probe_latency_ms} "
            f"| total_ms={trace.total_latency_ms} | infer_ms={trace.total_inference_latency_ms} "
            f"| est_cost={trace.total_cost_units_estimate} | errors={trace.has_errors}"
        )
        print(f"  reasons={est.reasons}")
        preview = trace.final_answer.replace("\n", " ")[:120]
        print(f"  answer_preview={preview!r}")

    return 0 if correct == len(tuning) else 1


if __name__ == "__main__":
    raise SystemExit(run_phase3_check())
