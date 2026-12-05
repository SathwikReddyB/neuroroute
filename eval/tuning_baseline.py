"""Run small and medium models on the tuning split only and log failures for review."""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

from app.core.models import Query
from app.models.registry import build_registry
from eval.graders import extract_final_answer_line, grade_case
from eval.schemas import EvalCase


EVAL_DIR = Path(__file__).resolve().parent
QUERIES_PATH = EVAL_DIR / "queries.jsonl"
FAILURES_PATH = EVAL_DIR / "tuning_failures.md"

NON_CODE_SYSTEM_PROMPT = (
    "Answer concisely and accurately. Show brief working only if needed, "
    "and ALWAYS end your response on its own final line as:\nFINAL: <answer>"
)
CODE_SYSTEM_PROMPT = (
    "Provide valid Python code inside a ```python block implementing the requested function."
)


def _format_prompt(query: Query, task_type: str) -> str:
    if task_type == "code":
        if not query.example_tests:
            return query.text
        tests_block = "\n".join(query.example_tests)
        return f"{query.text}\n\nExample tests:\n{tests_block}"
    return f"{query.text}\n\nEnd your response with one final line:\nFINAL: <answer>"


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
    md_sections: list[str] = [
        "# Tuning Split Failures & Docs-Without-Retrieval Inspection",
        "",
        "Run on the 40-query `tuning` split only (never `test`).",
        "",
    ]

    for tier in ("small", "medium"):
        model = registry.get_chat(tier)
        warm = model.warmup()
        print(
            f"\n=== Model: {tier} ({model.model_name}) | "
            f"warmup_ok={warm.success} | warmup_total={warm.latency_ms}ms | "
            f"warmup_load={warm.load_duration_ms}ms ==="
        )

        counts: dict[str, list[bool]] = defaultdict(list)
        failures: list[tuple[EvalCase, str, str, str]] = []
        docs_passes: list[tuple[EvalCase, str, str]] = []
        total_ms = 0.0
        infer_ms = 0.0
        load_ms = 0.0
        errors = 0

        for case in tuning_cases:
            query = case.to_query()
            sys_prompt = (
                CODE_SYSTEM_PROMPT if case.task_type == "code" else NON_CODE_SYSTEM_PROMPT
            )
            resp = model.generate(
                _format_prompt(query, case.task_type),
                system=sys_prompt,
                max_tokens=512,
            )
            total_ms += resp.latency_ms
            infer_ms += resp.inference_latency_ms
            load_ms += resp.load_duration_ms
            if not resp.success:
                errors += 1
                counts[case.task_type].append(False)
                failures.append((case, "", resp.error or "Model error", "MODEL_ERROR"))
                continue

            grade = grade_case(case, resp.text)
            counts[case.task_type].append(grade.passed)
            if not grade.passed:
                extracted = (
                    "(code block)"
                    if case.task_type == "code"
                    else extract_final_answer_line(resp.text)
                )
                failures.append((case, resp.text, extracted, grade.reason))
            elif case.task_type == "docs":
                docs_passes.append((case, resp.text, grade.reason))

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

        md_sections.append(f"## Model: `{tier}` (`{model.model_name}`) — {overall_pass}/{len(tuning_cases)}")
        md_sections.append("")
        md_sections.append(f"### Passed `docs` Without Retrieval ({len(docs_passes)})")
        if not docs_passes:
            md_sections.append("- None.")
        for case, raw, reason in docs_passes:
            md_sections.append(f"- **`{case.query_id}`**: {case.text}")
            md_sections.append(f"  - Gold: `{case.gold_answer}` | Reason: `{reason}`")
            md_sections.append(f"  - Raw output: {raw!r}")
        md_sections.append("")
        md_sections.append(f"### Failed Queries ({len(failures)})")
        md_sections.append("")
        for case, raw, extracted, reason in failures:
            md_sections.append(f"#### `{case.query_id}` ({case.task_type}, {case.difficulty})")
            md_sections.append(f"- **Query**: {case.text}")
            md_sections.append(f"- **Gold answer**: `{case.gold_answer}`")
            md_sections.append(f"- **Extracted final**: `{extracted}`")
            md_sections.append(f"- **Grader reason**: `{reason}`")
            md_sections.append("- **Classification**: _PENDING_REVIEW_")
            md_sections.append("- **Raw output**:")
            md_sections.append("```text")
            md_sections.append(raw)
            md_sections.append("```")
            md_sections.append("")

    FAILURES_PATH.write_text("\n".join(md_sections), encoding="utf-8")
    print(f"\nWrote failure log to {FAILURES_PATH}")


if __name__ == "__main__":
    run_tuning_baseline()
