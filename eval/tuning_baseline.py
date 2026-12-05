"""Run small and medium models on the tuning split only and report per-type accuracy."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from app.core.models import Query
from app.models.registry import build_registry
from eval.graders import grade_case
from eval.schemas import EvalCase


QUERIES_PATH = Path(__file__).resolve().parent / "queries.jsonl"
SYSTEM_PROMPT = (
    "Answer concisely and accurately. "
    "For math questions, end with 'Final answer: <number>'. "
    "For Python coding tasks, provide only valid Python code in a ```python block."
)


def _format_prompt(query: Query) -> str:
    if not query.example_tests:
        return query.text
    tests_block = "\n".join(query.example_tests)
    return f"{query.text}\n\nExample tests:\n{tests_block}"


def run_tuning_baseline() -> None:
    """Evaluate small and medium models on tuning split only (grouped by model)."""
    cases = [
        EvalCase.model_validate_json(line)
        for line in QUERIES_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    tuning_cases = [c for c in cases if c.split == "tuning"]
    assert len(tuning_cases) == 40

    registry = build_registry()

    for tier in ("small", "medium"):
        model = registry.get_chat(tier)
        warm = model.warmup()
        print(
            f"\n=== Model: {tier} ({model.model_name}) | "
            f"warmup_ok={warm.success} | warmup_total={warm.latency_ms}ms | "
            f"warmup_load={warm.load_duration_ms}ms ==="
        )

        counts: dict[str, list[bool]] = defaultdict(list)
        total_ms = 0.0
        infer_ms = 0.0
        load_ms = 0.0
        errors = 0

        for case in tuning_cases:
            query = case.to_query()
            resp = model.generate(_format_prompt(query), system=SYSTEM_PROMPT, max_tokens=512)
            total_ms += resp.latency_ms
            infer_ms += resp.inference_latency_ms
            load_ms += resp.load_duration_ms
            if not resp.success:
                errors += 1
                counts[case.task_type].append(False)
                print(f"  [{case.query_id}] ERROR: {resp.error}")
                continue

            grade = grade_case(case, resp.text)
            counts[case.task_type].append(grade.passed)

        overall_pass = sum(sum(v) for v in counts.values())
        print(
            f"Summary [{tier}]: overall={overall_pass}/{len(tuning_cases)} "
            f"({overall_pass / len(tuning_cases):.1%}) | errors={errors} | "
            f"mean_total={total_ms / len(tuning_cases):.1f}ms | "
            f"mean_infer={infer_ms / len(tuning_cases):.1f}ms | "
            f"total_load={load_ms:.1f}ms"
        )
        for task_type in ("math", "docs", "code", "chat"):
            results = counts[task_type]
            passed = sum(results)
            print(f"  - {task_type}: {passed}/{len(results)} ({passed / len(results):.1%})")


if __name__ == "__main__":
    run_tuning_baseline()
