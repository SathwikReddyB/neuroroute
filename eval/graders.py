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

from eval.schemas import EvalCase, RequiredTerm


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
_NUMERIC_TEXT_RE = re.compile(r"^[-+]?\d+(?:\.\d+)?%?$")
_AMBIGUOUS_MATH_TAIL_RE = re.compile(
    r"(?:\b\d+(?:\.\d+)?\s*(?:or|/)\s*\d+(?:\.\d+)?\b|±)",
    flags=re.IGNORECASE,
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


def _unwrap_latex(text: str) -> str:
    """Convert simple LaTeX fractions and inline math delimiters into plain text."""
    out = re.sub(r"\\(?:d?frac)\{([^{}]+)\}\{([^{}]+)\}", r"\1/\2", text)
    out = out.replace(r"\(", "").replace(r"\)", "")
    out = out.replace(r"\[", "").replace(r"\]", "")
    return out


def _has_ambiguous_math_candidates(segment: str, gold_raw: str) -> bool:
    stripped_problem_clauses = re.sub(
        r"\b(?:divisible\s+by|multiples?\s+of|between|from)\s+[^.;]+",
        "",
        segment,
        flags=re.IGNORECASE,
    )
    if "±" in stripped_problem_clauses:
        return True
    for left, right in re.findall(
        r"([-+]?\d+(?:,\d{3})*(?:\.\d+)?%?)\s*(?:\bor\b|/)\s*([-+]?\d+(?:,\d{3})*(?:\.\d+)?%?)",
        stripped_problem_clauses,
        flags=re.IGNORECASE,
    ):
        v1 = _parse_numeric_token(left)
        v2 = _parse_numeric_token(right)
        if v1 is not None and v2 is not None and abs(v1 - v2) > 1e-9:
            if re.search(
                rf"{re.escape(left)}\s+(?:or|/)\s+{re.escape(right)}",
                stripped_problem_clauses,
                re.I,
            ):
                return True
    if re.search(
        r"\b(?:either|between)\s+[-+]?\$?\d+(?:,\d{3})*(?:\.\d+)?\s+(?:or|and)\s+[-+]?\$?\d+",
        stripped_problem_clauses,
        flags=re.IGNORECASE,
    ):
        return True
    return False


def extract_final_answer_line(text: str) -> str:
    """Return the last 'FINAL: <answer>' payload if present, else the full text."""
    if not text:
        return ""
    matches = re.findall(r"(?im)\bFINAL:\s*(.+)$", text)
    for candidate in reversed(matches):
        cleaned = candidate.strip().strip("`").strip()
        if cleaned.startswith("**") and cleaned.endswith("**") and len(cleaned) > 4:
            cleaned = cleaned[2:-2].strip()
        if cleaned:
            return cleaned
    return text


def extract_final_number(text: str, gold_raw: str = "") -> float | None:
    """Extract the final numerical value from model output, rejecting hedging lists."""
    if not text or not text.strip():
        return None
    target = _unwrap_latex(extract_final_answer_line(text))

    for pattern in (
        r"####\s*([^\n]+)",
        r"\\boxed\{([^}]+)\}",
        r"(?:final\s+answer|answer)\s*(?:is|:|=)\s*(.+?)(?=\.(?:\s|$)|[;\n]|$)",
    ):
        matches = re.findall(pattern, target, flags=re.IGNORECASE)
        if matches:
            tail = matches[-1]
            if _has_ambiguous_math_candidates(tail, gold_raw):
                return None
            nums = _NUMBER_PATTERN.findall(tail)
            if nums:
                val = _parse_numeric_token(nums[-1])
                if val is not None:
                    return val

    cleaned_fallback = re.sub(
        r"\b(?:divisible\s+by|multiples?\s+of|between|from)\s+[^.;\n]+",
        "",
        target,
        flags=re.IGNORECASE,
    )
    last_lines = [ln.strip() for ln in cleaned_fallback.splitlines() if ln.strip()]
    if last_lines and _has_ambiguous_math_candidates(last_lines[-1], gold_raw):
        return None

    all_nums = _NUMBER_PATTERN.findall(cleaned_fallback) or _NUMBER_PATTERN.findall(target)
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

    pred = extract_final_number(prediction, case.gold_answer)
    if pred is None or math.isnan(pred) or math.isinf(pred):
        return GradeResult(
            case.query_id,
            case.task_type,
            False,
            "No unambiguous numeric answer found",
        )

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
    cleaned = _unwrap_latex(text).lower().strip()
    # Strip currency symbols and numeric thousands separators while keeping prose commas.
    cleaned = cleaned.replace("$", "")
    cleaned = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned


def _contains_phrase(haystack_norm: str, needle_raw: str) -> bool:
    needle = _normalize_text(needle_raw)
    if not needle:
        return False

    if _NUMERIC_TEXT_RE.match(needle):
        left = r"(?<![\w.])" if needle.startswith("-") else r"(?<![\w.-])"
        right = r"(?!\w|\.\d)" if needle.endswith("%") else r"(?![\w%]|\.\d)"
        pattern = rf"{left}{re.escape(needle)}{right}"
        return re.search(pattern, haystack_norm) is not None

    if needle[0].isdigit():
        left = r"(?<![\w.-])"
    elif needle[0] in "-[":
        left = r"(?<!\w)"
    else:
        left = r"(?<![\w-])"

    if needle[-1].isdigit():
        right = r"(?![\w%-]|\.\d)"
    elif needle[-1] in "-]":
        right = r"(?!\w)"
    else:
        right = r"(?![\w-])"

    pattern = rf"{left}{re.escape(needle)}{right}"
    return re.search(pattern, haystack_norm) is not None


def _allowed_variants(case: EvalCase) -> set[str]:
    allowed = {_normalize_text(case.gold_answer)}
    for alias in case.acceptable_answers:
        allowed.add(_normalize_text(alias))
    for req in case.required_terms:
        if isinstance(req, list):
            for variant in req:
                allowed.add(_normalize_text(variant))
        else:
            allowed.add(_normalize_text(req))
    return allowed


_BOUND_MODIFIERS = frozenset(
    {
        "higher",
        "later",
        "newer",
        "more",
        "above",
        "greater",
        "less",
        "fewer",
        "lower",
        "earlier",
        "older",
        "sooner",
    }
)


_PROSE_CONNECTORS = frozenset(
    {"and", "the", "a", "an", "to", "in", "for", "of", "with", "when", "if", "that", "which", "is", "are"}
)


def _detect_multiple_candidates(norm_pred: str, raw_pred: str, case: EvalCase) -> str | None:
    """Reject responses that hedge or enumerate multiple competing candidate answers."""
    allowed = [a for a in _allowed_variants(case) if a]

    # 0. Explicit 'either ... or ...' hedging when an expected answer appears inside it.
    for left_clause, right_clause in re.findall(
        r"\beither\b([^.\n;]{1,80})\bor\b([^.\n;]{1,80})", norm_pred
    ):
        left_in = any(_contains_phrase(left_clause, a) for a in allowed)
        right_in = any(_contains_phrase(right_clause, a) for a in allowed)
        if left_in != right_in:
            return f"Hedging 'either ... or ...' alternatives: '{left_clause.strip()}' vs '{right_clause.strip()}'"

    # 1. Explicit '<allowed> or <other>' / '<other> or <allowed>' (and '/') hedging.
    for cand in allowed:
        for m in re.finditer(
            rf"(?<!\w){re.escape(cand)}(?:\s+or\s+|\s*/\s*)([a-z0-9_.\-%+]+(?:\s+[a-z0-9_.\-%+]+)?)",
            norm_pred,
        ):
            other_full = m.group(1).strip(".,;:!?()[]'\" ")
            other_first = other_full.split()[0] if other_full else ""
            if not other_full:
                continue
            if any(_contains_phrase(other_full, a) or _contains_phrase(other_first, a) for a in allowed):
                continue
            if other_first in _BOUND_MODIFIERS and not other_full.startswith(("less than", "more than")):
                continue
            if other_first in _PROSE_CONNECTORS:
                continue
            return f"Multiple candidate alternatives found ('{cand}' vs '{other_full}')"

        for m in re.finditer(
            rf"([a-z0-9_.\-%+]+)(?:\s+or\s+|\s*/\s*){re.escape(cand)}(?!\w)",
            norm_pred,
        ):
            other = m.group(1).strip(".,;:!?()[]'\" ")
            if not other:
                continue
            if any(_contains_phrase(other, a) for a in allowed):
                continue
            if other in _BOUND_MODIFIERS or other in _PROSE_CONNECTORS:
                continue
            return f"Multiple candidate alternatives found ('{other}' vs '{cand}')"

    # 2. Comma-separated or numbered/bulleted multi-option lists for single-slot queries.
    if not case.required_terms and not case.gold_answer.startswith("["):
        # Check numbered/bulleted multi-line lists (e.g. "1. Au\n2. Ag") on raw text.
        list_lines = re.findall(r"(?m)^\s*(?:\d+[.)]|[-*])\s+\S+", raw_pred)
        if len(list_lines) >= 2:
            return "Multiple list candidates given for single answer"

        # Check comma-separated candidate list like "Au, Ag, or Cu" / "Tokyo, Kyoto, Osaka"
        comma_match = re.search(
            r"([a-z0-9_.+-]+(?:\s*,\s*[a-z0-9_.+-]+){2,})",
            norm_pred,
        )
        if comma_match:
            items = [
                p.strip(".,;:!?()[]'\" ")
                for p in comma_match.group(1).split(",")
                if p.strip()
            ]
            if len(items) >= 3 and any(
                any(_contains_phrase(item, a) for a in allowed if a) for item in items
            ):
                return f"Multiple comma-listed candidates: {items}"

    return None


def _matches_required_term(norm_pred: str, req: RequiredTerm) -> bool:
    if isinstance(req, list):
        return any(_contains_phrase(norm_pred, variant) for variant in req)
    return _contains_phrase(norm_pred, req)


def _grade_text_fact(case: EvalCase, prediction: str) -> GradeResult:
    graded_text = extract_final_answer_line(prediction)
    norm_pred = _normalize_text(graded_text)
    if not norm_pred:
        return GradeResult(case.query_id, case.task_type, False, "Empty answer")

    candidate_err = _detect_multiple_candidates(norm_pred, graded_text, case)
    if candidate_err:
        return GradeResult(case.query_id, case.task_type, False, candidate_err)

    if case.required_terms:
        missing = [
            req
            for req in case.required_terms
            if not _matches_required_term(norm_pred, req)
        ]
        if missing:
            return GradeResult(
                case.query_id,
                case.task_type,
                False,
                f"Missing required terms: {missing}",
            )
        return GradeResult(
            case.query_id,
            case.task_type,
            True,
            f"Matched all {len(case.required_terms)} required terms",
        )

    candidates = [case.gold_answer, *case.acceptable_answers]
    if any(_contains_phrase(norm_pred, cand) for cand in candidates):
        return GradeResult(case.query_id, case.task_type, True, f"Matched '{case.gold_answer}'")

    return GradeResult(
        case.query_id,
        case.task_type,
        False,
        f"Missing expected answer '{case.gold_answer}'",
    )


def grade_docs(case: EvalCase, prediction: str) -> GradeResult:
    """Grade docs answers by verifying expected fact and all required terms."""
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
