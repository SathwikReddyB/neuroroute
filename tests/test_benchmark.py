"""Phase 5 unit tests for benchmark math, Oracle selection, and report/chart output."""

from __future__ import annotations

from pathlib import Path

from app.core.models import Estimate, Query, RiskLevel, StopReason, TaskType, Trace
from eval.baselines import ORACLE_PATH_SPECS
from eval.benchmark import (
    _save_charts,
    _write_markdown_report,
    bootstrap_accuracy_ci,
    compute_oracle,
    percentile_stats,
    summarize_system,
)
from eval.graders import GradeResult
from eval.schemas import EvalCase


def _make_trace(query_id: str, cost: float, total_ms: float, load_ms: float) -> Trace:
    return Trace(
        query=Query(query_id=query_id, text="test"),
        estimate=Estimate(task_type=TaskType.CHAT, difficulty=0.2, risk=RiskLevel.LOW),
        final_answer="FINAL: 1",
        final_confidence=0.9,
        stop_reason=StopReason.CONFIDENCE_MET,
        total_latency_ms=total_ms,
        total_load_duration_ms=load_ms,
        total_inference_latency_ms=total_ms - load_ms,
        total_cost_units_estimate=cost,
    )


def test_bootstrap_and_percentiles() -> None:
    acc, lo, hi = bootstrap_accuracy_ci([True, True, False, True], n_resamples=500, seed=42)
    assert acc == 0.75
    assert 0.0 <= lo <= acc <= hi <= 1.0

    mean, p50, p95 = percentile_stats([10.0, 20.0, 30.0, 40.0, 100.0])
    assert mean == 40.0
    assert p50 == 30.0
    assert p95 >= 80.0


def test_oracle_picks_cheapest_correct_and_reports_none_correct() -> None:
    c1 = EvalCase(
        query_id="q1",
        task_type="chat",
        split="tuning",
        difficulty="easy",
        text="Q1",
        gold_answer="1",
    )
    c2 = EvalCase(
        query_id="q2",
        task_type="chat",
        split="tuning",
        difficulty="hard",
        text="Q2",
        gold_answer="2",
    )
    path_runs: dict[str, dict[str, tuple[Trace, GradeResult]]] = {
        spec.name: {} for spec in ORACLE_PATH_SPECS
    }
    # q1: always-small fails, retrieval+small passes (cost 80), always-medium passes (cost 300)
    path_runs["always-small"]["q1"] = (
        _make_trace("q1", 30.0, 100.0, 5.0),
        GradeResult("q1", "chat", False, "wrong"),
    )
    path_runs["retrieval+small"]["q1"] = (
        _make_trace("q1", 80.0, 150.0, 5.0),
        GradeResult("q1", "chat", True, "ok"),
    )
    path_runs["always-medium"]["q1"] = (
        _make_trace("q1", 300.0, 500.0, 5.0),
        GradeResult("q1", "chat", True, "ok"),
    )
    # q2: all evaluated paths fail
    path_runs["always-small"]["q2"] = (
        _make_trace("q2", 40.0, 110.0, 5.0),
        GradeResult("q2", "chat", False, "wrong"),
    )
    path_runs["always-medium"]["q2"] = (
        _make_trace("q2", 250.0, 450.0, 5.0),
        GradeResult("q2", "chat", False, "wrong"),
    )

    oracle_records, none_correct = compute_oracle([c1, c2], path_runs)
    assert none_correct == ["q2"]
    assert oracle_records[0][1].total_cost_units_estimate == 80.0
    assert oracle_records[0][2].passed is True
    assert oracle_records[1][2].passed is False


def test_report_and_charts_generation(tmp_path: Path) -> None:
    c1 = EvalCase(
        query_id="q1",
        task_type="math",
        split="tuning",
        difficulty="easy",
        text="1+1",
        gold_answer="2",
    )
    rec = [(c1, _make_trace("q1", 50.0, 200.0, 10.0), GradeResult("q1", "math", True, "ok"))]
    s = summarize_system("neuroroute", rec, oracle_acc=1.0)
    assert s["gap_to_oracle_pp"] == 0.0
    assert s["latency_infer_ms"]["mean"] == 190.0

    report_path = tmp_path / "tuning_report.md"
    _write_markdown_report(
        "tuning",
        [s],
        [],
        {"high (>=0.80)": [True]},
        [],
        [],
        report_path,
    )
    assert "NeuroRoute Benchmark Report" in report_path.read_text(encoding="utf-8")

    charts = _save_charts("tuning", [s], {"high (>=0.80)": [True]}, tmp_path)
    assert len(charts) == 3
    assert all(p.exists() and p.stat().st_size > 0 for p in charts)
