"""Deterministic evaluation graders for math, code, docs, and chat/factual tasks."""

from __future__ import annotations

import math
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path

from eval.schemas import EvalCase


@dataclass
class GradeResult:
    """Result of grading a single prediction against an EvalCase."""

    query_id: str
    task_type: str
    passed: bool
    reason: str


_NUMBER_PATTERN = re.compile(
    r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:/\d+)?%?"
)


def _parse_numeric_token(token: str) -> float | None:
    cleaned = token.strip().replace(",", "").rstrip("%")
    if not cleaned:
        return None
    try:
        if "/" in cleaned:
            return float(Fraction(cleaned))
        return float(cleaned)
    except (ValueError, ZeroDivisionError):
        return None


def extract_final_number(text: str) -> float | None:
    """Extract the final numerical value from model output."""
    if not text or not text.strip():
        return None

    for pattern in (
        r"####\s*([^\n]+)",
        r"\\boxed\{([^}]+)\}",
        r"(?:final\s+answer|answer)\s*(?:is|:|=)\s*(.+?)(?=\.(?:\s|$)|[;\n]|$)",
    ):
        matches = re.findall(pattern, text, flags=re.IGNORECASE)
        if matches:
            nums = _NUMBER_PATTERN.findall(matches[-1])
            if nums:
                val = _parse_numeric_token(nums[-1])
                if val is not None:
                    return val

    all_nums = _NUMBER_PATTERN.findall(text)
    for candidate in reversed(all_nums):
        val = _parse_numeric_token(candidate)
        if val is not None:
            return val
    return None


def grade_math(case: EvalCase, prediction: str) -> GradeResult:
    """Grade numeric math answers with tight relative/absolute tolerance."""
    gold = _parse_numeric_token(case.gold_answer)
    if gold is None:
        raise ValueError(f"Invalid numeric gold_answer for {case.query_id}: {case.gold_answer}")

    pred = extract_final_number(prediction)
    if pred is None or math.isnan(pred) or math.isinf(pred):
        return GradeResult(case.query_id, case.task_type, False, "No numeric answer found")

    tol = max(1e-4, 1e-4 * abs(gold))
    if abs(pred - gold) <= tol:
        return GradeResult(case.query_id, case.task_type, True, f"Matched {pred} == {gold}")
    return GradeResult(case.query_id, case.task_type, False, f"Expected {gold}, got {pred}")


_FENCE_PATTERN = re.compile(r"```(?:python|py)?\s*\n(.*?)```", flags=re.DOTALL | re.IGNORECASE)


def extract_python_code(text: str) -> str:
    """Extract Python source from fenced code blocks or raw text."""
    if not text:
        return ""
    blocks = _FENCE_PATTERN.findall(text)
    if blocks:
        return "\n\n".join(b.strip() for b in blocks if b.strip())
    return text.strip()


def run_python_tests(code: str, tests: list[str], timeout_s: float = 5.0) -> tuple[bool, str]:
    """Execute Python code plus assertion lines in a temporary directory subprocess."""
    if not code.strip():
        return False, "Empty code output"
    if not tests:
        return False, "No tests provided"

    script = f"{code.rstrip()}\n\n" + "\n".join(tests) + "\n"
    with tempfile.TemporaryDirectory(prefix="neuroroute_grade_") as tmpdir:
        script_path = Path(tmpdir) / "check_solution.py"
        script_path.write_text(script, encoding="utf-8")
        try:
            proc = subprocess.run(
                [sys.executable, str(script_path)],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                timeout=timeout_s,
            )
        except subprocess.TimeoutExpired:
            return False, f"Timed out after {timeout_s}s"

    if proc.returncode == 0:
        return True, f"Passed {len(tests)} tests"
    err = (proc.stderr or proc.stdout or "Non-zero exit").strip()
    return False, err.splitlines()[-1] if err else "Test failure"


def grade_code(case: EvalCase, prediction: str) -> GradeResult:
    """Grade code answers against both example and hidden tests."""
    code = extract_python_code(prediction)
    all_tests = list(case.example_tests) + list(case.hidden_tests)
    passed, reason = run_python_tests(code, all_tests)
    return GradeResult(case.query_id, case.task_type, passed, reason)


def _normalize_text(text: str) -> str:
    cleaned = text.lower().strip()
    cleaned = cleaned.replace("$", "").replace(",", "")
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def _contains_phrase(haystack_norm: str, needle_raw: str) -> bool:
    needle = _normalize_text(needle_raw)
    if not needle:
        return False
    pattern = rf"(?<!\w){re.escape(needle)}(?!\w)"
    return re.search(pattern, haystack_norm) is not None


def _grade_text_fact(case: EvalCase, prediction: str) -> GradeResult:
    norm_pred = _normalize_text(prediction)
    if not norm_pred:
        return GradeResult(case.query_id, case.task_type, False, "Empty answer")

    candidates = [case.gold_answer, *case.acceptable_answers]
    matched_candidate = any(_contains_phrase(norm_pred, cand) for cand in candidates)
    if not matched_candidate:
        return GradeResult(
            case.query_id,
            case.task_type,
            False,
            f"Missing expected answer '{case.gold_answer}'",
        )

    missing_terms = [
        term for term in case.required_terms if not _contains_phrase(norm_pred, term)
    ]
    if missing_terms:
        return GradeResult(
            case.query_id,
            case.task_type,
            False,
            f"Missing required terms: {missing_terms}",
        )
    return GradeResult(case.query_id, case.task_type, True, f"Matched '{case.gold_answer}'")


def grade_docs(case: EvalCase, prediction: str) -> GradeResult:
    """Grade docs answers by verifying expected fact and required terms."""
    return _grade_text_fact(case, prediction)


def grade_chat(case: EvalCase, prediction: str) -> GradeResult:
    """Grade chat/factual answers by boundary-aware normalized matching."""
    return _grade_text_fact(case, prediction)


def grade_case(case: EvalCase, prediction: str) -> GradeResult:
    """Dispatch an EvalCase to its deterministic task grader."""
    if case.task_type == "math":
        return grade_math(case, prediction)
    if case.task_type == "code":
        return grade_code(case, prediction)
    if case.task_type == "docs":
        return grade_docs(case, prediction)
    if case.task_type == "chat":
        return grade_chat(case, prediction)
    raise ValueError(f"Unsupported task_type: {case.task_type}")
