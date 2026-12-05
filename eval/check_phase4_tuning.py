"""Phase 4 tuning check: accuracy, escalations, latency, confidence calibration, near-topic checks."""

from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from app.core.config import load_config
from app.core.models import BudgetMode, Query, RiskLevel, TaskType
from app.models.registry import build_registry
from app.router.controller import NeuroRouteController
from app.router.estimator import ComplexityEstimator
from app.tools.retrieval import HybridRetriever
from eval.graders import grade_case
from eval.schemas import EvalCase


QUERIES_PATH = Path(__file__).resolve().parent / "queries.jsonl"


def run_phase4_tuning_check() -> int:
    cfg = load_config()
    registry = build_registry(cfg)
    registry.embeddings.warmup()
    for tier in ("small", "medium", "verifier"):
        registry.get_chat(tier).warmup()

    retriever = HybridRetriever(registry.embeddings)
    retriever.build_index()

    # 1. Near-topic general questions & Amazon S3 risk check
    estimator = ComplexityEstimator(cfg, retriever=retriever)
    near_topic = [
        "What is the SLA uptime guarantee of Amazon S3 Standard?",
        "How does AES-256-GCM authenticated encryption work?",
        "What is the difference between symmetric AES encryption and RSA?",
        "Which default TCP port does SSH use?",
        "Which default TCP port does MQTT over TLS use?",
        "Which TCP port does PostgreSQL listen on by default?",
        "How long are Linux audit logs kept by default in syslog?",
    ]
    print("=== Near-Topic & Risk Sanity Check ===")
    for q_text in near_topic:
        est = estimator.estimate(Query(text=q_text))
        print(
            f"  {q_text!r} -> type={est.task_type.value}, risk={est.risk.value}, "
            f"vec={est.probe_top_vector_score:.3f}, bm25={est.probe_top_bm25_score:.2f}, "
            f"reasons={est.reasons}"
        )

    # 2. Run NeuroRouteController on the 40 tuning queries ONLY
    cases = [
        EvalCase.model_validate_json(line)
        for line in QUERIES_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    tuning = [c for c in cases if c.split == "tuning"]
    assert len(tuning) == 40

    controller = NeuroRouteController(cfg, registry, retriever=retriever)

    per_type: dict[str, list[bool]] = defaultdict(list)
    buckets: dict[str, list[bool]] = defaultdict(list)
    wrong_high_conf: list[tuple[EvalCase, object, str]] = []
    stop_counts: Counter[str] = Counter()
    diag_counts: Counter[str] = Counter()
    escalated_count = 0
    total_ms = 0.0
    infer_ms = 0.0
    total_cost = 0.0

    for case in tuning:
        trace = controller.run(case.to_query(budget=BudgetMode.BALANCED))
        grade = grade_case(case, trace.final_answer)
        per_type[case.task_type].append(grade.passed)
        total_ms += trace.total_latency_ms
        infer_ms += trace.total_inference_latency_ms
        total_cost += trace.total_cost_units_estimate
        stop_counts[trace.stop_reason.value] += 1
        for d in trace.diagnoses:
            diag_counts[d.code.value] += 1
        if trace.escalations:
            escalated_count += 1

        if trace.final_confidence >= 0.80:
            bucket = "high (>=0.80)"
        elif trace.final_confidence >= 0.50:
            bucket = "medium (0.50-0.79)"
        else:
            bucket = "low (<0.50)"
        buckets[bucket].append(grade.passed)

        if not grade.passed and trace.final_confidence >= cfg.budgets["balanced"].confidence_threshold:
            wrong_high_conf.append((case, trace, grade.reason))

    overall_ok = sum(sum(v) for v in per_type.values())
    print(
        f"\n=== NeuroRoute (balanced) on 40 Tuning Queries ===\n"
        f"Accuracy: {overall_ok}/40 ({overall_ok / 40:.1%}) | "
        f"Escalations: {escalated_count}/40 ({escalated_count / 40:.1%}) | "
        f"Mean total latency: {total_ms / 40:.1f}ms (infer: {infer_ms / 40:.1f}ms) | "
        f"Mean est cost: {total_cost / 40:.1f} units"
    )
    for t in ("math", "docs", "code", "chat"):
        vals = per_type[t]
        print(f"  - {t}: {sum(vals)}/{len(vals)} ({sum(vals) / len(vals):.1%})")

    print("\nStop reasons:", dict(stop_counts))
    print("Diagnoses seen:", dict(diag_counts))

    print("\n=== Confidence vs Correctness Table ===")
    for b in ("high (>=0.80)", "medium (0.50-0.79)", "low (<0.50)"):
        vals = buckets.get(b, [])
        acc = f"{sum(vals)}/{len(vals)} ({sum(vals) / len(vals):.1%})" if vals else "0/0 (n/a)"
        print(f"  {b:<20}: {acc}")

    print(f"\n=== Wrong Answers Marked High Confidence ({len(wrong_high_conf)}) ===")
    for case, trace, reason in wrong_high_conf:
        path = " -> ".join(f"{n.node_type.value}:{n.target}" for n in trace.nodes)
        print(
            f"- {case.query_id} ({case.task_type}) | conf={trace.final_confidence} | "
            f"stop={trace.stop_reason.value} | path=[{path}] | escalations={trace.escalations}\n"
            f"  grader_reason={reason} | gold={case.gold_answer!r}\n"
            f"  final_answer={trace.final_answer!r}\n"
            f"  diagnoses={[{'node': d.node_id, 'code': d.code.value, 'score': d.score, 'evidence': d.evidence} for d in trace.diagnoses]}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(run_phase4_tuning_check())
