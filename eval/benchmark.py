"""Phase 5 benchmark runner: baselines, grouped Oracle, NeuroRoute, metrics, and charts."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from app.core.config import load_config
from app.core.models import BudgetMode, TaskType, Trace
from app.models.registry import build_registry
from app.router.controller import NeuroRouteController
from app.router.executor import GraphExecutor
from app.tools.retrieval import HybridRetriever
from eval.baselines import (
    BASELINE_NAMES,
    ORACLE_PATH_SPECS,
    PathSpec,
    run_static_path,
    warmup_all_models,
)
from eval.graders import GradeResult, grade_case
from eval.schemas import EvalCase


EVAL_DIR = Path(__file__).resolve().parent
QUERIES_PATH = EVAL_DIR / "queries.jsonl"
DEFAULT_RESULTS_DIR = EVAL_DIR / "results"
DEFAULT_CACHE_DIR = EVAL_DIR / "cache"


def load_cases(split: str) -> list[EvalCase]:
    """Load EvalCases filtered by split ('tuning' or 'test')."""
    cases = [
        EvalCase.model_validate_json(line)
        for line in QUERIES_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    return [c for c in cases if c.split == split]


def bootstrap_accuracy_ci(
    outcomes: list[bool],
    n_resamples: int = 2000,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Return (mean_acc, ci_low, ci_high) via deterministic bootstrap."""
    if not outcomes:
        return 0.0, 0.0, 0.0
    arr = np.asarray(outcomes, dtype=np.float64)
    mean_acc = float(arr.mean())
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(arr), size=(n_resamples, len(arr)))
    means = arr[idx].mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return mean_acc, float(lo), float(hi)


def percentile_stats(values: list[float]) -> tuple[float, float, float]:
    """Return (mean, p50, p95) for a numeric sequence."""
    if not values:
        return 0.0, 0.0, 0.0
    arr = np.asarray(values, dtype=np.float64)
    return (
        round(float(arr.mean()), 2),
        round(float(np.percentile(arr, 50)), 2),
        round(float(np.percentile(arr, 95)), 2),
    )


def summarize_system(
    name: str,
    records: list[tuple[EvalCase, Trace, GradeResult]],
    oracle_acc: float | None = None,
) -> dict[str, Any]:
    """Compute full accuracy, latency (with/without load), cost, and escalation metrics."""
    outcomes = [g.passed for _, _, g in records]
    acc, ci_lo, ci_hi = bootstrap_accuracy_ci(outcomes)
    tot_lat = [t.total_latency_ms for _, t, _ in records]
    inf_lat = [t.total_inference_latency_ms for _, t, _ in records]
    load_lat = [t.total_load_duration_ms for _, t, _ in records]
    costs = [t.total_cost_units_estimate for _, t, _ in records]

    lat_mean, lat_p50, lat_p95 = percentile_stats(tot_lat)
    inf_mean, inf_p50, inf_p95 = percentile_stats(inf_lat)
    cost_mean, cost_p50, cost_p95 = percentile_stats(costs)
    esc_count = sum(1 for _, t, _ in records if t.escalations)
    err_count = sum(1 for _, t, _ in records if t.has_errors)

    per_type: dict[str, dict[str, Any]] = {}
    for task_type in ("math", "docs", "code", "chat"):
        sub = [g.passed for c, _, g in records if c.task_type == task_type]
        per_type[task_type] = {
            "passed": sum(sub),
            "total": len(sub),
            "accuracy": round(sum(sub) / len(sub), 4) if sub else 0.0,
        }

    return {
        "system": name,
        "correct": sum(outcomes),
        "total": len(outcomes),
        "accuracy": round(acc, 4),
        "ci_95": [round(ci_lo, 4), round(ci_hi, 4)],
        "gap_to_oracle_pp": round((oracle_acc - acc) * 100.0, 2)
        if oracle_acc is not None
        else None,
        "latency_total_ms": {"mean": lat_mean, "p50": lat_p50, "p95": lat_p95},
        "latency_infer_ms": {"mean": inf_mean, "p50": inf_p50, "p95": inf_p95},
        "load_duration_total_ms": round(sum(load_lat), 2),
        "cost_units_estimate": {
            "mean": cost_mean,
            "p50": cost_p50,
            "p95": cost_p95,
            "total": round(sum(costs), 2),
        },
        "escalation_count": esc_count,
        "escalation_rate": round(esc_count / len(records), 4) if records else 0.0,
        "error_traces": err_count,
        "per_type": per_type,
    }


def compute_oracle(
    cases: list[EvalCase],
    path_runs: dict[str, dict[str, tuple[Trace, GradeResult]]],
) -> tuple[list[tuple[EvalCase, Trace, GradeResult]], list[str]]:
    """Select cheapest correct Oracle path per query; track queries where none succeeded."""
    oracle_records: list[tuple[EvalCase, Trace, GradeResult]] = []
    none_correct_ids: list[str] = []

    for case in cases:
        correct_candidates: list[tuple[float, float, str, Trace, GradeResult]] = []
        fallback_candidates: list[tuple[float, float, str, Trace, GradeResult]] = []
        for spec in ORACLE_PATH_SPECS:
            entry = path_runs[spec.name].get(case.query_id)
            if entry is None:
                continue
            trace, grade = entry
            item = (
                trace.total_cost_units_estimate,
                trace.total_latency_ms,
                spec.name,
                trace,
                grade,
            )
            if grade.passed:
                correct_candidates.append(item)
            else:
                fallback_candidates.append(item)

        if correct_candidates:
            correct_candidates.sort(key=lambda x: (x[0], x[1]))
            _, _, _, best_trace, best_grade = correct_candidates[0]
            oracle_records.append((case, best_trace, best_grade))
        else:
            none_correct_ids.append(case.query_id)
            fallback_candidates.sort(key=lambda x: (x[0], x[1]))
            _, _, _, best_trace, best_grade = fallback_candidates[0]
            oracle_records.append((case, best_trace, best_grade))

    return oracle_records, none_correct_ids


def _save_charts(
    split: str,
    summaries: list[dict[str, Any]],
    confidence_buckets: dict[str, list[bool]],
    out_dir: Path,
) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    saved: list[Path] = []

    # 1. Pareto chart: Accuracy vs Mean Cost Units Estimate & Mean Inference Latency
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.8))
    for row in summaries:
        x_cost = row["cost_units_estimate"]["mean"]
        y_acc = row["accuracy"] * 100.0
        x_lat = row["latency_infer_ms"]["mean"]
        label = row["system"]
        marker = "*" if label == "neuroroute" else ("D" if label == "oracle" else "o")
        size = 180 if label in ("neuroroute", "oracle") else 80
        ax1.scatter(x_cost, y_acc, s=size, marker=marker, label=label)
        ax1.annotate(label, (x_cost, y_acc), textcoords="offset points", xytext=(5, 4), fontsize=8)
        ax2.scatter(x_lat, y_acc, s=size, marker=marker, label=label)
        ax2.annotate(label, (x_lat, y_acc), textcoords="offset points", xytext=(5, 4), fontsize=8)

    ax1.set_title(f"{split.title()} Split: Accuracy vs Est. Cost Units")
    ax1.set_xlabel("Mean Estimated Cost Units (weight * tokens)")
    ax1.set_ylabel("Accuracy (%)")
    ax1.grid(alpha=0.3)

    ax2.set_title(f"{split.title()} Split: Accuracy vs Inference Latency")
    ax2.set_xlabel("Mean Inference Latency without load_duration (ms)")
    ax2.set_ylabel("Accuracy (%)")
    ax2.grid(alpha=0.3)

    fig.tight_layout()
    pareto_path = out_dir / f"{split}_pareto.png"
    fig.savefig(pareto_path, dpi=150)
    plt.close(fig)
    saved.append(pareto_path)

    # 2. Per-type accuracy bar chart
    task_types = ["math", "docs", "code", "chat"]
    x = np.arange(len(task_types))
    width = 0.8 / max(1, len(summaries))
    fig, ax = plt.subplots(figsize=(11, 5))
    for i, row in enumerate(summaries):
        vals = [row["per_type"][t]["accuracy"] * 100.0 for t in task_types]
        ax.bar(x + (i - (len(summaries) - 1) / 2) * width, vals, width=width, label=row["system"])
    ax.set_xticks(x)
    ax.set_xticklabels([t.upper() for t in task_types])
    ax.set_ylim(0, 108)
    ax.set_ylabel("Accuracy (%)")
    ax.set_title(f"{split.title()} Split: Per-Type Accuracy")
    ax.legend(fontsize=8, ncol=2)
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    per_type_path = out_dir / f"{split}_per_type.png"
    fig.savefig(per_type_path, dpi=150)
    plt.close(fig)
    saved.append(per_type_path)

    # 3. Confidence calibration chart
    bucket_names = ["high (>=0.80)", "medium (0.50-0.79)", "low (<0.50)"]
    accs = []
    counts = []
    for b in bucket_names:
        vals = confidence_buckets.get(b, [])
        counts.append(len(vals))
        accs.append((sum(vals) / len(vals) * 100.0) if vals else 0.0)

    fig, ax = plt.subplots(figsize=(7, 4.2))
    bars = ax.bar(bucket_names, accs)
    for bar, count, acc in zip(bars, counts, accs):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 2.0,
            f"{acc:.1f}% (n={count})",
            ha="center",
            fontsize=9,
        )
    ax.set_ylim(0, 112)
    ax.set_ylabel("Accuracy (%)")
    ax.set_title(f"NeuroRoute ({split.title()}): Confidence Calibration")
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    conf_path = out_dir / f"{split}_confidence.png"
    fig.savefig(conf_path, dpi=150)
    plt.close(fig)
    saved.append(conf_path)

    return saved


def _write_markdown_report(
    split: str,
    summaries: list[dict[str, Any]],
    oracle_none_correct: list[str],
    confidence_buckets: dict[str, list[bool]],
    wrong_high_conf: list[tuple[EvalCase, Trace, GradeResult]],
    nr_beats_oracle: list[str],
    out_path: Path,
) -> None:
    lines: list[str] = [
        f"# NeuroRoute Benchmark Report (`{split}` split)",
        "",
        "## Oracle Scope & Methodology",
        f"- **Oracle candidate paths ({len(ORACLE_PATH_SPECS)})**: "
        + ", ".join(f"`{p.name}`" for p in ORACLE_PATH_SPECS)
        + " (calculator paths run on `math` and `docs` queries).",
        "- **Note**: NeuroRoute can also execute dynamic code-repair (`repair:<tier>`) and grounded-regeneration (`regenerate_grounded`) paths outside the static Oracle candidate list.",
        "- **Latency accounting**: All baselines and NeuroRoute were warmed up first, static Oracle paths were grouped by model tier to reduce Ollama model swapping, and NeuroRoute ran sequentially end-to-end with real probe, verifier, repair, and escalation latencies (no cached latency). Both total latency and inference-only latency (`total - load_duration`) are reported.",
        "- **Cost units**: Relative estimates (`model_weight * total_tokens`), not monetary currency.",
        "",
        "## Overall Comparison",
        "",
        "| System | Correct | Accuracy (95% Bootstrap CI) | Gap to Oracle | p50 / p95 Total (ms) | p50 / p95 Infer (ms) | Mean Est. Cost | Esc. Rate |",
        "|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for s in summaries:
        ci_lo, ci_hi = s["ci_95"]
        gap = f"{s['gap_to_oracle_pp']:+.1f} pp" if s["gap_to_oracle_pp"] is not None else "0.0 pp"
        tot = s["latency_total_ms"]
        inf = s["latency_infer_ms"]
        cost = s["cost_units_estimate"]["mean"]
        esc = f"{s['escalation_rate']:.1%}" if s["system"] == "neuroroute" else "n/a"
        lines.append(
            f"| `{s['system']}` | {s['correct']}/{s['total']} | "
            f"{s['accuracy']:.1%} [{ci_lo:.1%}, {ci_hi:.1%}] | {gap} | "
            f"{tot['p50']:.0f} / {tot['p95']:.0f} | {inf['p50']:.0f} / {inf['p95']:.0f} | "
            f"{cost:.1f} | {esc} |"
        )

    lines.extend(
        [
            "",
            "## Per-Type Accuracy",
            "",
            "| System | Math | Docs | Code | Chat |",
            "|---|---:|---:|---:|---:|",
        ]
    )
    for s in summaries:
        pt = s["per_type"]
        lines.append(
            f"| `{s['system']}` | "
            + " | ".join(
                f"{pt[t]['passed']}/{pt[t]['total']} ({pt[t]['accuracy']:.1%})"
                for t in ("math", "docs", "code", "chat")
            )
            + " |"
        )

    lines.extend(
        [
            "",
            "## Oracle Unsolved Queries",
            f"- Queries where **none** of the {len(ORACLE_PATH_SPECS)} static Oracle paths passed: "
            f"**{len(oracle_none_correct)}** -> `{oracle_none_correct}`",
            f"- Queries where **NeuroRoute passed while static Oracle failed**: "
            f"**{len(nr_beats_oracle)}** -> `{nr_beats_oracle}`",
            "",
            "## NeuroRoute Confidence Quality",
            "",
            "| Confidence Bucket | Correct | Total | Accuracy |",
            "|---|---:|---:|---:|",
        ]
    )
    for b in ("high (>=0.80)", "medium (0.50-0.79)", "low (<0.50)"):
        vals = confidence_buckets.get(b, [])
        acc_str = f"{sum(vals) / len(vals):.1%}" if vals else "n/a"
        lines.append(f"| `{b}` | {sum(vals)} | {len(vals)} | {acc_str} |")

    lines.extend(
        [
            "",
            f"### Wrong Answers Marked High Confidence ({len(wrong_high_conf)})",
        ]
    )
    if not wrong_high_conf:
        lines.append("- None.")
    for case, trace, grade in wrong_high_conf:
        path = " -> ".join(f"{n.node_type.value}:{n.target}" for n in trace.nodes)
        lines.append(
            f"- **`{case.query_id}`** ({case.task_type}): conf={trace.final_confidence}, "
            f"stop=`{trace.stop_reason.value}`, path=`[{path}]`, escalations=`{trace.escalations}`, "
            f"grader=`{grade.reason}`"
        )

    out_path.write_text("\n".join(lines), encoding="utf-8")


def run_benchmark(
    split: str,
    out_dir: Path = DEFAULT_RESULTS_DIR,
    cache_dir: Path = DEFAULT_CACHE_DIR,
) -> dict[str, Any]:
    """Run all Oracle/baseline paths (grouped by model) and NeuroRoute sequentially."""
    cases = load_cases(split)
    assert cases, f"No cases found for split={split}"

    cfg = load_config()
    registry = build_registry(cfg)
    warmup_all_models(registry)

    retriever = HybridRetriever(registry.embeddings)
    retriever.build_index()
    executor = GraphExecutor(registry, retriever=retriever)

    # 1. Run static Oracle/baseline paths grouped by PathSpec (and model) to avoid swapping.
    path_runs: dict[str, dict[str, tuple[Trace, GradeResult]]] = defaultdict(dict)
    for idx, spec in enumerate(ORACLE_PATH_SPECS, start=1):
        print(f"[{idx}/{len(ORACLE_PATH_SPECS) + 1}] Running static path: {spec.name} ({split})...", flush=True)
        for case in cases:
            if spec.quantitative_only and case.task_type not in ("math", "docs"):
                continue
            query = case.to_query(budget=BudgetMode.BALANCED)
            trace = run_static_path(spec, query, TaskType(case.task_type), executor)
            grade = grade_case(case, trace.final_answer)
            path_runs[spec.name][case.query_id] = (trace, grade)

    # 2. Run NeuroRoute sequentially (live, uncached latency including probe/verifier/repairs).
    print(f"[{len(ORACLE_PATH_SPECS) + 1}/{len(ORACLE_PATH_SPECS) + 1}] Running NeuroRoute (balanced, {split})...", flush=True)
    controller = NeuroRouteController(cfg, registry, retriever=retriever)
    nr_records: list[tuple[EvalCase, Trace, GradeResult]] = []
    for case in cases:
        query = case.to_query(budget=BudgetMode.BALANCED)
        trace = controller.run(query)
        grade = grade_case(case, trace.final_answer)
        nr_records.append((case, trace, grade))

    # 3. Compute Oracle and summaries.
    oracle_records, oracle_none_correct = compute_oracle(cases, path_runs)
    oracle_acc = sum(1 for _, _, g in oracle_records if g.passed) / len(oracle_records)

    summaries: list[dict[str, Any]] = []
    for bname in BASELINE_NAMES:
        recs = [
            (case, path_runs[bname][case.query_id][0], path_runs[bname][case.query_id][1])
            for case in cases
        ]
        summaries.append(summarize_system(bname, recs, oracle_acc=oracle_acc))
    summaries.append(summarize_system("neuroroute", nr_records, oracle_acc=oracle_acc))
    summaries.append(summarize_system("oracle", oracle_records, oracle_acc=oracle_acc))

    # Confidence calibration & high-conf wrong answers
    confidence_buckets: dict[str, list[bool]] = defaultdict(list)
    wrong_high_conf: list[tuple[EvalCase, Trace, GradeResult]] = []
    threshold = cfg.budgets["balanced"].confidence_threshold
    for case, trace, grade in nr_records:
        if trace.final_confidence >= 0.80:
            bucket = "high (>=0.80)"
        elif trace.final_confidence >= 0.50:
            bucket = "medium (0.50-0.79)"
        else:
            bucket = "low (<0.50)"
        confidence_buckets[bucket].append(grade.passed)
        if not grade.passed and trace.final_confidence >= threshold:
            wrong_high_conf.append((case, trace, grade))

    oracle_pass_map = {c.query_id: g.passed for c, _, g in oracle_records}
    nr_beats_oracle = [
        c.query_id for c, _, g in nr_records if g.passed and not oracle_pass_map[c.query_id]
    ]

    # 4. Save raw traces, replay cache, summary JSON, markdown report, and charts.
    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)

    raw_traces_path = out_dir / f"{split}_traces.jsonl"
    with raw_traces_path.open("w", encoding="utf-8") as handle:
        for system_name in BASELINE_NAMES:
            for case in cases:
                tr, gr = path_runs[system_name][case.query_id]
                handle.write(
                    json.dumps(
                        {
                            "system": system_name,
                            "query_id": case.query_id,
                            "task_type": case.task_type,
                            "passed": gr.passed,
                            "grader_reason": gr.reason,
                            "trace": tr.model_dump(mode="json"),
                        }
                    )
                    + "\n"
                )
        for case, tr, gr in nr_records:
            handle.write(
                json.dumps(
                    {
                        "system": "neuroroute",
                        "query_id": case.query_id,
                        "task_type": case.task_type,
                        "passed": gr.passed,
                        "grader_reason": gr.reason,
                        "trace": tr.model_dump(mode="json"),
                    }
                )
                + "\n"
            )

    # Replay cache stores full outputs per path for deterministic inspection/replay (never latency).
    replay_path = cache_dir / f"{split}_replay.json"
    replay_payload = {
        "split": split,
        "note": "Cached outputs for replay inspection only; reported latencies come strictly from live sequential runs.",
        "systems": {
            s["system"]: s for s in summaries
        },
        "neuroroute_traces": [
            {"query_id": c.query_id, "passed": g.passed, "trace": t.model_dump(mode="json")}
            for c, t, g in nr_records
        ],
    }
    replay_path.write_text(json.dumps(replay_payload, indent=2), encoding="utf-8")

    summary_json_path = out_dir / f"{split}_summary.json"
    summary_payload = {
        "split": split,
        "n_queries": len(cases),
        "oracle_paths": [p.name for p in ORACLE_PATH_SPECS],
        "oracle_none_correct": oracle_none_correct,
        "nr_beats_oracle": nr_beats_oracle,
        "summaries": summaries,
        "confidence_buckets": {
            b: {
                "correct": sum(v),
                "total": len(v),
                "accuracy": round(sum(v) / len(v), 4) if v else None,
            }
            for b, v in confidence_buckets.items()
        },
        "wrong_high_confidence": [
            {
                "query_id": c.query_id,
                "task_type": c.task_type,
                "confidence": t.final_confidence,
                "stop_reason": t.stop_reason.value,
                "escalations": t.escalations,
                "grader_reason": g.reason,
            }
            for c, t, g in wrong_high_conf
        ],
    }
    summary_json_path.write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")

    report_md_path = out_dir / f"{split}_report.md"
    _write_markdown_report(
        split,
        summaries,
        oracle_none_correct,
        confidence_buckets,
        wrong_high_conf,
        nr_beats_oracle,
        report_md_path,
    )
    chart_paths = _save_charts(split, summaries, confidence_buckets, out_dir)

    print(report_md_path.read_text(encoding="utf-8"))
    print(f"Saved raw traces -> {raw_traces_path}")
    print(f"Saved summary    -> {summary_json_path}")
    print(f"Saved charts     -> {[str(p) for p in chart_paths]}")
    return summary_payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Run NeuroRoute Phase 5 benchmark.")
    parser.add_argument("--split", choices=("tuning", "test"), default="tuning")
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    args = parser.parse_args()
    run_benchmark(args.split, out_dir=args.out_dir)


if __name__ == "__main__":
    main()
